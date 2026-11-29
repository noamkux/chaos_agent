#!/usr/bin/env bash
# Runs the lab on its EC2 instance (infra/lab-ec2) from this laptop: code is written and pushed here,
# the instance only pulls. Every command opens SSH for this laptop's address first (allow-my-ip.sh),
# and reads the instance's address from AWS, since it changes on every start.
#
# Usage:
#   lab/remote.sh status          the instance's state and address
#   lab/remote.sh sync            git pull there, then rebuild only what changed since the last sync:
#                                 servers/mcp/ loads the MCP image and restarts its servers,
#                                 orchestrator/ loads its image, the chart, the apps or up.sh run up.sh
#   lab/remote.sh shell           SSH there, with Grafana's port 3000 forwarded
#   lab/remote.sh grafana         Grafana on http://localhost:3000 until Ctrl+C
#   lab/remote.sh night           lab/eval-night.sh check, then run in tmux session "night", which
#                                 survives a dropped SSH (shell, then tmux attach -t night)
#   lab/remote.sh logs [folder]   copy ~/chaos-night/<folder> from there to here; no folder lists them
#   lab/remote.sh stop | start    stop the instance between sessions (the disk stays, the CPU is not
#                                 billed), or start it again and wait for the kind nodes
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="$REPO_DIR/infra/lab-ec2"

tf_output() { terraform -chdir="$TF_DIR" output -raw "$1"; }
INSTANCE="$(tf_output instance_id)"
REGION="$(tf_output region)"
KEY="$(tf_output private_key_path)"

# The host key is remembered by instance, not by address: a start with a new address needs no
# confirmation, and a new machine (destroy, apply) gets its own entry instead of a mismatch warning.
SSH_OPTS=(
  -i "$KEY"
  -o "HostKeyAlias=chaos-lab-$INSTANCE"
  -o "UserKnownHostsFile=$HOME/.ssh/known_hosts_chaos_lab"
  -o StrictHostKeyChecking=accept-new
  -o ServerAliveInterval=30
)

state() {
  aws ec2 describe-instances --region "$REGION" --instance-ids "$INSTANCE" \
    --query 'Reservations[0].Instances[0].State.Name' --output text
}

public_ip() {
  local ip
  ip="$(aws ec2 describe-instances --region "$REGION" --instance-ids "$INSTANCE" \
    --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)"
  if [[ "$ip" == "None" || -z "$ip" ]]; then
    echo "the instance has no address (state: $(state)); lab/remote.sh start" >&2
    exit 1
  fi
  echo "$ip"
}

# Sets IP and opens SSH for this laptop; every command that reaches the instance starts here.
connect() {
  "$TF_DIR/allow-my-ip.sh" >/dev/null
  IP="$(public_ip)"
}

# The arguments are a command line for the instance's shell, so expanding them here is the point.
# shellcheck disable=SC2029
on_lab() { ssh "${SSH_OPTS[@]}" "ubuntu@$IP" "$@"; }

cmd_sync() {
  connect
  on_lab 'bash -s' <<'REMOTE'
set -euo pipefail
cd ~/chaos_agent
git pull --ff-only -q
head="$(git rev-parse HEAD)"
last="$(cat ~/.chaos-lab-synced 2>/dev/null || true)"
if [[ "$last" == "$head" ]]; then
  echo "already at $(git log --oneline -1)"
  exit 0
fi
# No earlier sync, or one git no longer knows: rebuild everything.
if [[ -n "$last" ]] && git cat-file -e "$last^{commit}" 2>/dev/null; then
  changed="$(git diff --name-only "$last" "$head")"
else
  changed="$(printf '%s\n' servers/mcp/ orchestrator/ charts/)"
fi

mcp=false; orchestrator=false; up=false
grep -q '^servers/mcp/' <<<"$changed" && mcp=true
grep -q '^orchestrator/' <<<"$changed" && orchestrator=true
grep -qE '^(charts/|lab/apps/|lab/[^/]*-values\.yaml$|lab/kind-config\.yaml$|lab/up\.sh$)' <<<"$changed" && up=true

if $mcp; then lab/dev.sh load mcp; fi
if $orchestrator; then lab/dev.sh load orchestrator; fi
if $up; then lab/up.sh; fi
if $mcp; then
  for deploy in $(kubectl -n chaos-system get deploy -o name | grep -- '-mcp-'); do
    kubectl -n chaos-system rollout restart "$deploy"
  done
  for deploy in $(kubectl -n chaos-system get deploy -o name | grep -- '-mcp-'); do
    kubectl -n chaos-system rollout status "$deploy" --timeout=180s
  done
fi

echo "$head" > ~/.chaos-lab-synced
echo "synced to $(git log --oneline -1) (mcp: $mcp, orchestrator: $orchestrator, up.sh: $up)"
REMOTE
}

cmd_shell() {
  connect
  ssh "${SSH_OPTS[@]}" -t -L 3000:localhost:3000 "ubuntu@$IP"
}

cmd_grafana() {
  connect
  echo "Grafana: http://localhost:3000, user admin, password:"
  on_lab "kubectl -n monitoring get secret grafana -o jsonpath='{.data.admin-password}' | base64 -d; echo"
  ssh "${SSH_OPTS[@]}" -o ExitOnForwardFailure=yes -L 3000:localhost:3000 "ubuntu@$IP" \
    'kubectl -n monitoring port-forward svc/grafana 3000:80'
}

cmd_night() {
  connect
  if on_lab 'tmux has-session -t night 2>/dev/null'; then
    echo "a night is already running there: lab/remote.sh shell, then tmux attach -t night" >&2
    exit 1
  fi
  on_lab 'cd ~/chaos_agent && lab/eval-night.sh check'
  # exec bash keeps the window open after the night ends, so its last lines can still be read.
  on_lab "tmux new -d -s night 'cd ~/chaos_agent && lab/eval-night.sh run; exec bash'"
  echo "the night runs in tmux session night: lab/remote.sh shell, then tmux attach -t night"
}

cmd_logs() {
  connect
  if [[ -z "${1:-}" ]]; then
    on_lab 'ls -1 ~/chaos-night 2>/dev/null || echo "no ~/chaos-night there yet"'
    return
  fi
  mkdir -p "$HOME/chaos-night"
  scp -r "${SSH_OPTS[@]}" "ubuntu@$IP:chaos-night/$1" "$HOME/chaos-night/"
  echo "copied to $HOME/chaos-night/$1"
}

cmd_stop() {
  aws ec2 stop-instances --region "$REGION" --instance-ids "$INSTANCE" >/dev/null
  aws ec2 wait instance-stopped --region "$REGION" --instance-ids "$INSTANCE"
  echo "stopped"
}

cmd_start() {
  aws ec2 start-instances --region "$REGION" --instance-ids "$INSTANCE" >/dev/null
  aws ec2 wait instance-running --region "$REGION" --instance-ids "$INSTANCE"
  connect
  for _ in $(seq 30); do
    on_lab true 2>/dev/null && break
    sleep 5
  done
  # kind's containers come back by themselves (restart unless-stopped); wait until every node is Ready.
  on_lab 'kubectl wait --for=condition=Ready nodes --all --timeout=300s'
  echo "running at $IP"
}

case "${1:-}" in
  status) echo "$(state) $(public_ip 2>/dev/null || true)" ;;
  sync) cmd_sync ;;
  shell) cmd_shell ;;
  grafana) cmd_grafana ;;
  night) cmd_night ;;
  logs) cmd_logs "${2:-}" ;;
  stop) cmd_stop ;;
  start) cmd_start ;;
  *) sed -n '6,18p' "$0" >&2; exit 2 ;;
esac

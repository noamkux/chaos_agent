#!/usr/bin/env bash
# Runs the lab on its EC2 instance (infra/lab-ec2) from this laptop: code is written and pushed here,
# the instance only pulls. Every command opens SSH for this laptop's address first (allow-my-ip.sh),
# and reads the instance's address from AWS, since it changes on every start.
#
# Usage:
#   lab/remote.sh status          the instance's state and address, and whether it runs the code on
#                                 origin/main (and whether this laptop has commits not pushed yet)
#   lab/remote.sh sync            git pull there, then rebuild only what changed since the last sync:
#                                 servers/ loads the servers' image and restarts its servers,
#                                 orchestrator/ loads its image, the chart, the apps or up.sh run up.sh
#   lab/remote.sh shell           SSH there, with Grafana's port 3000 forwarded
#   lab/remote.sh grafana         Grafana on http://localhost:3000 until Ctrl+C
#   lab/remote.sh night           sync, lab/eval-night.sh check, then run in tmux session "night",
#                                 which survives a dropped SSH (shell, then tmux attach -t night)
#   lab/remote.sh dump            pg_dump of the instance's database to ~/chaos-dumps here: the runs
#                                 and the memory, kept when the instance is destroyed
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

# The short commit on origin/main, and how many commits this laptop has that are not pushed yet.
main_commit() {
  git -C "$REPO_DIR" fetch -q origin main
  git -C "$REPO_DIR" rev-parse --short origin/main
}
unpushed() { git -C "$REPO_DIR" rev-list --count origin/main..HEAD; }

cmd_status() {
  local now ip synced main
  now="$(state)"
  if [[ "$now" != "running" ]]; then
    echo "$now"
    return
  fi
  connect
  ip="$IP"
  synced="$(on_lab 'cut -c1-7 ~/.chaos-lab-synced 2>/dev/null || echo none')"
  main="$(main_commit)"
  if [[ "$main" == "$synced"* ]]; then
    echo "running $ip, synced $synced, origin/main $main (up to date)"
  else
    echo "running $ip, synced $synced, origin/main $main (behind: lab/remote.sh sync)"
  fi
  if [[ "$(unpushed)" -gt 0 ]]; then
    echo "this laptop has $(unpushed) commit(s) not pushed: they reach the lab only after git push and sync"
  fi
}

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
  changed="$(printf '%s\n' servers/ orchestrator/ charts/)"
fi

servers=false; orchestrator=false; up=false
grep -q '^servers/' <<<"$changed" && servers=true
grep -q '^orchestrator/' <<<"$changed" && orchestrator=true
# An app's target.yaml, roe.yaml and ground_truth.yaml are read by the runs and the eval, never applied
# to the cluster, so a change to them alone needs no up.sh.
grep -vE '^lab/apps/[^/]+/(target|roe|ground_truth)\.yaml$' <<<"$changed" \
  | grep -qE '^(charts/|lab/apps/|lab/[^/]*-values\.yaml$|lab/kind-config\.yaml$|lab/up\.sh$)' && up=true

if $servers; then lab/dev.sh load servers; fi
if $orchestrator; then lab/dev.sh load orchestrator; fi
if $up; then lab/up.sh; fi
if $servers; then
  for deploy in $(kubectl -n chaos-system get deploy -o name | grep -E -- '-(cluster-api|load-runner)$'); do
    kubectl -n chaos-system rollout restart "$deploy"
  done
  for deploy in $(kubectl -n chaos-system get deploy -o name | grep -E -- '-(cluster-api|load-runner)$'); do
    kubectl -n chaos-system rollout status "$deploy" --timeout=180s
  done
fi

echo "$head" > ~/.chaos-lab-synced
echo "synced to $(git log --oneline -1) (servers: $servers, orchestrator: $orchestrator, up.sh: $up)"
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
  # A night on yesterday's code is a night lost: it always starts from what is on origin/main.
  main_commit >/dev/null
  if [[ "$(unpushed)" -gt 0 ]]; then
    echo "warning: this laptop has $(unpushed) commit(s) not pushed; the night runs without them" >&2
  fi
  cmd_sync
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

cmd_dump() {
  connect
  local dir="$HOME/chaos-dumps" file
  file="$dir/chaos-$(date +%Y%m%d-%H%M).dump"
  mkdir -p "$dir"
  # Through a temporary file, so a dump cut off by a dropped SSH never looks like a whole one.
  on_lab 'bash -s' >"$file.part" <<'REMOTE'
kubectl -n chaos-system exec chaos-agent-postgresql-0 -c postgres -- \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc'
REMOTE
  if [[ "$(head -c 5 "$file.part")" != "PGDMP" ]]; then
    echo "the dump is not a pg_dump archive; kept as $file.part" >&2
    exit 1
  fi
  mv "$file.part" "$file"
  echo "$file ($(du -h "$file" | cut -f1))"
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
  status) cmd_status ;;
  sync) cmd_sync ;;
  shell) cmd_shell ;;
  grafana) cmd_grafana ;;
  night) cmd_night ;;
  logs) cmd_logs "${2:-}" ;;
  dump) cmd_dump ;;
  stop) cmd_stop ;;
  start) cmd_start ;;
  *) sed -n '/^# Usage:/,/^set -euo/p' "$0" | sed '$d' >&2; exit 2 ;;
esac

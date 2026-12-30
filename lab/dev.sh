#!/usr/bin/env bash
# Runs everything a local orchestrator run needs, in the background, from one terminal:
# port-forwards to Postgres (5432), cluster-api (8081) and load-runner (8082). Restarts all of them on
# every "up", so a port-forward left behind by a restarted pod cannot linger. The servers run the code of
# the image in the cluster: after a change to servers/, "load servers" and restart their Deployments.
#
# Usage:
#   lab/dev.sh up        start (or restart) everything, then check every server's tools
#   lab/dev.sh status    show what listens and which tools each server exposes
#   lab/dev.sh down      stop everything
#   eval "$(lab/dev.sh env)"   set PG* and SERVERS_TOKEN for the orchestrator in this shell
#   lab/dev.sh load servers|orchestrator   build an image as :dev and load it into the cluster's
#                        control-plane only (where the chart runs it), then remove the untagged copies
#                        that every earlier load left behind (import-*), which filled the disk before
#
# Settings: NAMESPACE (chaos-system), RELEASE (chaos-agent). Logs go to $LOG_DIR (/tmp/chaos-agent-dev).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAMESPACE="${NAMESPACE:-chaos-system}"
RELEASE="${RELEASE:-chaos-agent}"
CLUSTER="${CLUSTER:-chaos-lab}"
LOG_DIR="${LOG_DIR:-/tmp/chaos-agent-dev}"

# name, local port, Service, Service port
FORWARDS=(
  "postgres 5432 $RELEASE-postgresql 5432"
  "cluster-api 8081 $RELEASE-cluster-api 8081"
  "load-runner 8082 $RELEASE-load-runner 8081"
)
PORTS=(5432 8081 8082)

# The pid of whatever listens on a local port, or nothing. Never fails: with set -e and pipefail, a
# grep that finds nothing would otherwise stop the whole script without a word.
listener() {
  ss -ltnpH "sport = :$1" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2 || true
}

stop_all() {
  for port in "${PORTS[@]}"; do
    pid="$(listener "$port")"
    if [ -n "$pid" ]; then
      kill "$pid" 2>/dev/null || true
      echo "stopped pid $pid on port $port"
    fi
  done
  # Port-forwards whose pod is gone no longer listen, but may still be running.
  pkill -f "port-forward svc/$RELEASE-" 2>/dev/null || true
}

wait_for_port() {
  local port="$1" name="$2"
  for _ in $(seq 1 30); do
    [ -n "$(listener "$port")" ] && return 0
    sleep 0.5
  done
  echo "ERROR: $name did not start listening on $port; see $LOG_DIR/$name.log" >&2
  tail -5 "$LOG_DIR/$name.log" >&2
  return 1
}

# The token every call to the servers carries, read from the cluster and never written to a file.
servers_token() {
  kubectl -n "$NAMESPACE" get secret "$RELEASE-servers-token" -o jsonpath='{.data.token}' | base64 -d
}

# Every server's tools, so a server running old code shows at once.
show_tools() {
  local forward name port tools
  for forward in "${FORWARDS[@]:1}"; do
    read -r name port _ _ <<< "$forward"
    # The header goes through stdin, so the token is never on a command line.
    if tools="$(printf 'Authorization: Bearer %s' "$(servers_token)" \
        | curl -fsS --max-time 10 -H @- "http://127.0.0.1:$port/tools" | jq -r '[.[].name] | sort | join(", ")')"; then
      printf '%-12s %s: %s\n' "$name" "$port" "$tools"
    else
      printf '%-12s %s: NOT REACHABLE\n' "$name" "$port"
    fi
  done
}

up() {
  mkdir -p "$LOG_DIR"
  stop_all
  kubectl -n "$NAMESPACE" rollout status deploy "$RELEASE-cluster-api" "$RELEASE-load-runner" --timeout=120s >/dev/null
  for forward in "${FORWARDS[@]}"; do
    read -r name port service service_port <<< "$forward"
    nohup kubectl -n "$NAMESPACE" port-forward "svc/$service" "$port:$service_port" \
      > "$LOG_DIR/$name.log" 2>&1 &
  done
  for forward in "${FORWARDS[@]}"; do
    read -r name port _ _ <<< "$forward"
    wait_for_port "$port" "$name"
  done
  echo "everything is up; logs in $LOG_DIR"
  show_tools
}

status() {
  for port in "${PORTS[@]}"; do
    pid="$(listener "$port")"
    echo "port $port: ${pid:+listening, pid $pid}${pid:-NOT listening}"
  done
  show_tools
}

load_image() {
  local image dir
  case "${1:-}" in
    servers) image=chaos-agent-servers:dev dir="$REPO_DIR/servers" ;;
    orchestrator) image=chaos-agent-orchestrator:dev dir="$REPO_DIR/orchestrator" ;;
    *) echo "usage: $0 load servers|orchestrator" >&2; exit 2 ;;
  esac
  docker build -t "$image" "$dir"
  # Only the control-plane: the chart pins the servers and the orchestrator there, and every node
  # that gets a copy is one more copy on the same small disk.
  kind load docker-image "$image" --name "$CLUSTER" --nodes "$CLUSTER-control-plane"
  docker exec "$CLUSTER-control-plane" sh -c \
    "crictl images | awk '\$1 ~ /import-/ {print \$3}' | sort -u | xargs -r crictl rmi" >/dev/null || true
  # The cluster has its copy now: drop Docker's, and the build cache, at once. Building both images
  # with their caches kept took the disk down to a few hundred MB. The next build starts cold.
  docker image rm "$image" >/dev/null
  docker builder prune -f >/dev/null
  docker image prune -f >/dev/null
  df -h / | tail -1
}

env_vars() {
  # The password and the token are read from the cluster on every call and never written to a file.
  local password
  password="$(kubectl -n "$NAMESPACE" get secret "$RELEASE-postgresql" -o jsonpath='{.data.password}' | base64 -d)"
  printf 'export PGHOST=127.0.0.1 PGPORT=5432 PGDATABASE=chaos PGUSER=chaos PGPASSWORD=%q SERVERS_TOKEN=%q\n' "$password" "$(servers_token)"
}

case "${1:-}" in
  up) up ;;
  status) status ;;
  down) stop_all ;;
  env) env_vars ;;
  load) load_image "${2:-}" ;;
  *) echo "usage: $0 up | status | down | env | load servers|orchestrator" >&2; exit 2 ;;
esac

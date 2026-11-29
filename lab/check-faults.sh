#!/usr/bin/env bash
# Checks that every kind of fault acts, in about 3 minutes: each is created by the disrupt server's own code
# (create_fault, with the selector it builds from the workload), its effect measured directly, then deleted
# (delete_fault) and checked gone. A fault Chaos Mesh reports as injected can still do nothing (a delay
# limited by to did nothing through a Service, ADR-0015), so the effect is measured, not the status.
#
# The faults act on a Deployment of its own, nettest (curl, in the app's namespace), and on frontend's
# replies; nothing else in the app is touched. Needs kubectl on the lab's cluster and the MCP server's
# Python packages, from .venv as lab/dev.sh uses them.
#
# Usage: lab/check-faults.sh [namespace]     (boutique by default; its frontend Service must answer on 80)
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
NS="${1:-boutique}"
# The lab's scripts run the code from this folder with the packages of .venv (made once:
# python3 -m venv .venv && .venv/bin/pip install kubernetes mcp 'psycopg[binary]' pyyaml pgvector).
PYTHON="${PYTHON:-$( [ -x "$REPO_DIR/.venv/bin/python" ] && echo "$REPO_DIR/.venv/bin/python" || echo python3 )}"
DURATION_S=60   # Chaos Mesh stops a fault by itself after this and 30 s more, if the script dies first
PASSED=0
FAILED=0
FAULTS=()   # "kind name" of every fault created, deleted again on exit

# create_fault and delete_fault from servers/mcp/disrupt.py, run here with this machine's kubeconfig.
disrupt() {
  (cd "$REPO_DIR/servers/mcp" && ALLOWED_NAMESPACES="$NS" DURATION_S="$DURATION_S" "$PYTHON" - "$@" <<'PY'
import json, os, sys, uuid
import disrupt
action, namespace = sys.argv[1], sys.argv[2]
if action == "create":
    name, fault, params, to = sys.argv[3], sys.argv[4], json.loads(sys.argv[5]), sys.argv[6] or None
    out = disrupt.create_fault(namespace, "apps/Deployment", name, fault, params, int(os.environ["DURATION_S"]),
                               f"chaos-fault-{uuid.uuid4().hex[:12]}", to)
    print(out["fault_kind"], out["fault_name"])
else:
    print(json.dumps(disrupt.delete_fault(namespace, sys.argv[3], sys.argv[4])))
PY
  )
}

create() {   # workload fault params [to]; prints "kind name"
  local made
  made="$(disrupt create "$NS" "$1" "$2" "$3" "${4:-}" 2>&1)" || { echo "create failed: $made" >&2; return 1; }
  FAULTS+=("$made")
  sleep 5
  echo "$made"
}

delete() {   # "kind name"
  local kind name
  read -r kind name <<< "$1"
  disrupt delete "$NS" "$kind" "$name" > /dev/null
}

gone() {     # "kind name": the object is deleted (Chaos Mesh may keep it a few seconds for its finalizer)
  local kind name resource
  read -r kind name <<< "$1"
  resource="$(echo "${kind#*/}" | tr '[:upper:]' '[:lower:]')"
  for _ in $(seq 1 15); do
    kubectl -n "$NS" get "$resource" "$name" > /dev/null 2>&1 || return 0
    sleep 2
  done
  return 1
}

injected() { # "kind name": what Chaos Mesh says, for the report
  local kind name resource
  read -r kind name <<< "$1"
  resource="$(echo "${kind#*/}" | tr '[:upper:]' '[:lower:]')"
  kubectl -n "$NS" get "$resource" "$name" \
    -o jsonpath='{range .status.conditions[?(@.type=="AllInjected")]}{.status}{end}' 2>/dev/null
}

result() {   # name ok detail
  if [ "$2" = ok ]; then PASSED=$((PASSED + 1)); printf 'PASS  %-34s %s\n' "$1" "$3"
  else FAILED=$((FAILED + 1)); printf 'FAIL  %-34s %s\n' "$1" "$3"; fi
}

nettest_pod() { kubectl -n "$NS" get pod -l app=nettest -o jsonpath='{.items[0].metadata.name}'; }
in_nettest() { kubectl -n "$NS" exec "$(nettest_pod)" -- "$@"; }
# Seconds for one request to frontend through its Service, or "fail" when it did not complete in 5 s
# (curl prints its time even then, so only its exit status tells).
through_service() {
  local t
  t="$(in_nettest curl -s -o /dev/null --max-time 5 -w '%{time_total}' "http://frontend:80/" 2>/dev/null)" && echo "$t" || echo fail
}
slower_than() { [ "$1" != fail ] && awk -v t="$1" -v m="$2" 'BEGIN { exit !(t >= m) }'; }
# A delay acted: the request took at least that long, or so long that it did not complete (frontend's
# home page makes about ten calls, each delayed).
delayed() { [ "$1" = fail ] || slower_than "$1" "$2"; }
# CPU cores nettest's container used over 5 seconds, from its cgroup.
cpu_cores() {
  local a b
  a="$(in_nettest sh -c "awk '/usage_usec/ {print \$2}' /sys/fs/cgroup/cpu.stat")"
  sleep 5
  b="$(in_nettest sh -c "awk '/usage_usec/ {print \$2}' /sys/fs/cgroup/cpu.stat")"
  awk -v a="$a" -v b="$b" 'BEGIN { printf "%.2f", (b - a) / 5000000 }'
}
image() { kubectl -n "$NS" get pod -l app=nettest -o jsonpath='{.items[0].spec.containers[0].image}'; }
restarts() { kubectl -n "$NS" get pod -l app=nettest -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}'; }
ready() { kubectl -n "$NS" get pod -l app=nettest -o jsonpath='{.items[0].status.containerStatuses[0].ready}'; }

cleanup() {
  local fault
  for fault in "${FAULTS[@]}"; do delete "$fault" 2>/dev/null; done
  kubectl -n "$NS" delete deployment nettest --ignore-not-found --wait=false > /dev/null
}
trap cleanup EXIT

echo "nettest: a curl Deployment in $NS"
kubectl -n "$NS" create deployment nettest --image=curlimages/curl -- sleep 3600 > /dev/null
kubectl -n "$NS" rollout status deployment nettest --timeout=120s > /dev/null || { echo "nettest did not start"; exit 1; }
base="$(through_service)"; base="$(through_service)"
echo "frontend through its Service, no fault: ${base}s"
echo

# 1. A delay limited by to, through the Service: the case that did nothing with direction to.
if f="$(create nettest network '{"action": "delay", "latency": "1000ms"}' frontend)"; then
  t="$(through_service)"; delayed "$t" 1.0 && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no; after="$(through_service)"
  slower_than "$after" 1.0 && ok=no
  result "network delay, to frontend" "$ok" "$t with it, $after after"
else result "network delay, to frontend" no "not created, see above"; fi
# 2. A delay of every reply of a workload, no to.
if f="$(create frontend network '{"action": "delay", "latency": "1000ms"}')"; then
  t="$(through_service)"; delayed "$t" 1.0 && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no; after="$(through_service)"
  slower_than "$after" 1.0 && ok=no
  result "network delay, every reply of frontend" "$ok" "$t with it, $after after"
else result "network delay, every reply of frontend" no "not created, see above"; fi
# 3. A partition: the request does not get through.
if f="$(create nettest network '{"action": "partition"}' frontend)"; then
  t="$(through_service)"; [ "$t" = fail ] && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no; after="$(through_service)"
  [ "$after" = fail ] && ok=no
  result "network partition, to frontend" "$ok" "$t with it, $after after"
else result "network partition, to frontend" no "not created, see above"; fi
# 4. Packet loss: retransmits make requests slow, or fail.
if f="$(create nettest network '{"action": "loss", "loss": 50}' frontend)"; then
  times=""; slow=0
  for _ in 1 2 3 4 5; do
    t="$(through_service)"; times="$times $t"
    { [ "$t" = fail ] || slower_than "$t" 0.2; } && slow=$((slow + 1))
  done
  [ "$slow" -ge 2 ] && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no
  result "network loss 50%, to frontend" "$ok" "$slow of 5 slow or failed:$times"
else result "network loss 50%, to frontend" no "not created, see above"; fi
# 5. CPU stress: the container uses about a core.
if f="$(create nettest stress '{"cpu_workers": 1, "cpu_load": 100}')"; then
  c="$(cpu_cores)"; awk -v c="$c" 'BEGIN { exit !(c >= 0.5) }' && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no; sleep 3; after="$(cpu_cores)"
  result "stress, 1 CPU worker" "$ok" "$c cores with it, $after after"
else result "stress, 1 CPU worker" no "not created, see above"; fi
# 6. Memory stress: the container holds about 128 MB more.
mem() { in_nettest cat /sys/fs/cgroup/memory.current; }
before="$(mem)"
if f="$(create nettest stress '{"memory_workers": 1, "memory_mb": 128}')"; then
  sleep 5; during="$(mem)"
  grown=$(( (during - before) / 1048576 )); [ "$grown" -ge 100 ] && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no
  result "stress, 128 MB of memory" "$ok" "${grown} MB more with it"
else result "stress, 128 MB of memory" no "not created, see above"; fi
# 7. Pod failure: Chaos Mesh swaps the container's image for a pause image, so the process is gone (a
# workload with a readiness probe also stops being ready; nettest has none), and puts it back after.
image0="$(image)"
if f="$(create nettest pod '{"action": "failure", "pods": "one"}')"; then
  for _ in $(seq 1 10); do [ "$(image)" != "$image0" ] && break; sleep 2; done
  during="$(image)"; [ "$during" != "$image0" ] && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no
  for _ in $(seq 1 30); do [ "$(image)" = "$image0" ] && [ "$(ready)" = true ] && break; sleep 2; done
  [ "$(image)" = "$image0" ] && [ "$(ready)" = true ] || ok=no
  result "pod failure" "$ok" "image $during with it, $(image) after"
else result "pod failure" no "not created, see above"; fi
# 8. Container kill: the container restarts in place.
r0="$(restarts)"
if f="$(create nettest pod '{"action": "container_kill", "pods": "one"}')"; then
  for _ in $(seq 1 10); do [ "$(restarts)" -gt "$r0" ] && break; sleep 2; done
  r1="$(restarts)"; [ "$r1" -gt "$r0" ] && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no
  result "container kill" "$ok" "restarts $r0 -> $r1"
else result "container kill" no "not created, see above"; fi
# 9. A clock offset acts on the processes running at injection, which a new kubectl exec is not, so only
# Chaos Mesh's status and the deletion are checked here.
if f="$(create nettest time '{"offset": "+1h"}')"; then
  i="$(injected "$f")"; [ "$i" = True ] && ok=ok || ok=no
  delete "$f"; gone "$f" || ok=no
  result "time +1h (status only)" "$ok" "AllInjected=$i"
else result "time +1h (status only)" no "not created, see above"; fi

echo
left="$(kubectl -n "$NS" get networkchaos,stresschaos,podchaos,timechaos -l chaos-agent.io/fault=true --no-headers 2>/dev/null | wc -l)"
if [ "$left" -eq 0 ]; then result "no fault left behind" ok ""; else result "no fault left behind" no "$left left"; fi
echo
echo "$PASSED passed, $FAILED failed"
[ "$FAILED" -eq 0 ]

#!/usr/bin/env bash
# The live demo: one experiment the dashboard shows in about three minutes, a weakness that shows only
# under traffic. CPU stress inside currencyservice while 10 users a second per journey arrive: its
# liveness probe fails under the load and restarts it, and every journey fails until it is back (run 64).
# It runs from a copy of lab/apps/boutique with that rate, so target.yaml itself never changes, then
# prints the pods' restarts before and after. Follow it on the dashboard (lab/remote.sh grafana), on the
# newest run: Current experiment, and the coloured row of every journey.
#
# Usage: lab/demo.sh          (on the lab machine, with the cluster up)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
PYTHON="${PYTHON:-$( [ -x "$REPO_DIR/.venv/bin/python" ] && echo "$REPO_DIR/.venv/bin/python" || echo python3 )}"
RATE=10
APP="$(mktemp -d)"
trap 'rm -rf "$APP"' EXIT

cp "$REPO_DIR/lab/apps/boutique/roe.yaml" "$REPO_DIR/lab/apps/boutique/target.yaml" "$APP/"
"$PYTHON" - "$APP/target.yaml" "$RATE" <<'PY'
import sys
path, rate = sys.argv[1], sys.argv[2]
text = open(path).read()
old = "new_users_per_second: 2 "
assert text.count(old) == 1, "target.yaml no longer has new_users_per_second: 2"
open(path, "w").write(text.replace(old, f"new_users_per_second: {rate} "))
PY

restarts() {
  kubectl -n boutique get pods -l app=currencyservice \
    -o jsonpath='{range .items[*]}{.metadata.name} restarts={.status.containerStatuses[0].restartCount}{"\n"}{end}'
}

echo "== currencyservice before"
restarts
"$SCRIPT_DIR/dev.sh" up > /dev/null && eval "$("$SCRIPT_DIR/dev.sh" env)"
echo "== CPU stress in currencyservice, $RATE users a second per journey (follow it on the dashboard)"
"$PYTHON" -u "$REPO_DIR/eval/baseline.py" load --limit 1 --app-dir "$APP"
echo "== currencyservice after"
restarts

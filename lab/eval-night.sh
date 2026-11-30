#!/usr/bin/env bash
# The overnight eval (ADR-0032): every configuration several times, on the lab machine (infra/lab-ec2)
# left alone, so the results are not shaped by other work on the same CPU. lab/remote.sh night starts it
# in tmux there, so a dropped SSH does not stop it.
#
# Usage: lab/eval-night.sh check   checks everything the night needs; changes nothing
#        lab/eval-night.sh score <log folder>   scores a night again (after the ground truth changed),
#                                  into score-<HHMM>.md in that folder, beside the night's own score.md
#        lab/eval-night.sh sonnet  only Sonnet again, 3 runs on the hardened app then 3 on the weak one,
#                                  each from empty memory, after a change to the prompt (DEADLINE=17:00
#                                  for a day); the random runs of a night stay as they are
#        lab/eval-night.sh run     the night, most important first, until DEADLINE (default 08:00),
#                                  every run with Chaos Mesh faults:
#          1. boutique: the random baseline with seeds 1 to 3 (eval/baseline.py random), then Sonnet 3
#             times (memory from empty, so each run remembers the ones before it)
#          2. boutique-hardened, the control group: random with seeds 1 to 3, Sonnet 3 times (its own
#             memory, from empty), then back to the weak app
#        Boutique measures 60 s after every restore (target.yaml), so a run of 15 experiments takes
#        about 7 minutes more than with 30 s, and the estimates below include it.
#          3. bank (Bank of Anthos, its own namespace, running beside boutique): Sonnet twice (its own
#             memory, from empty), random with seeds 1 and 2
#        The reduced baseline of the first night is not run again: eval/score.py judges stored runs again,
#        so its runs are scored against the current ground truth by their ids.
#        A step starts only if its estimate ends before DEADLINE less FINISH_MIN; a run still going at
#        DEADLINE less FINISH_MIN is stopped and its change undone. Then the weak app and the memory are
#        put back, and every app's runs are scored into score.md, each against its own ground truth.
#
# What you see: before every step a banner (where the night is, what the step does, the time left),
# then the step live: a model run through lab/watch-run.sh (what the model says, plans and gets back)
# until WATCH_UNTIL (default 01:00), then one progress line every 5 minutes; a run without a model prints
# every experiment as it ends. cat ~/chaos-night/<stamp>/status shows the same at any time.
#
# Nothing wasted: a model run that fails or runs no experiment counts as a failure, and after
# MAX_AGENT_FAILURES in a row model runs pause for AGENT_PAUSE_MIN, then one is tried again (a bad key
# or no network would fail every one of them, each in a minute); a run with the wrong model stops the
# model runs for the night. Pending undos are run at once (eval/baseline.py
# undo) before the app is switched. If the hardened app cannot come up, the night goes on with the weak
# app. The night stops only when the lab does not get healthy again, or the disk is almost full.
#
# Memory: the agent's memory is the rows of knowledge_chunks for a namespace, and the hardened app runs
# in the same namespace as the weak one. So before each series the rows of its namespace are moved to a
# table of their own (knowledge_chunks_night_<stamp>_<series>), and at the end the weak app's Sonnet
# memory is put back; the bank's memory of the night stays in place. Nothing is dropped.
#
# Ctrl+C once: stops after the current step, then puts the weak app and the memory back and scores.
# Ctrl+C twice: exits at once and prints what is still running. Every child ignores Ctrl+C, so a run is
# never cut in the middle of an experiment.
# Logs: ~/chaos-night/<stamp>/: night.log, status, steps.tsv (start, end, step, result, the run it made),
# vmstat.log and docker-stats.log (the machine's load, to check a broke against a CPU spike), score.md,
# and one log per step.
set -uo pipefail
# The lab machine's clock is UTC. DEADLINE, WATCH_UNTIL and every time in the logs are read in the time
# zone of whoever watches the night, Israel unless TZ says otherwise, so 08:00 is 08:00 on their clock.
export TZ="${TZ:-Asia/Jerusalem}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
NAMESPACE="boutique"
SYSTEM_NAMESPACE="chaos-system"
RELEASE="chaos-agent"
CONTEXT="kind-chaos-lab"
PG_POD="$RELEASE-postgresql-0"
WEAK="$REPO_DIR/lab/apps/boutique"
HARDENED="$REPO_DIR/lab/apps/boutique-hardened"
WEAK_TRUTH="$WEAK/ground_truth.yaml"
HARDENED_TRUTH="$HARDENED/ground_truth.yaml"
BANK="$REPO_DIR/lab/apps/bank"
BANK_NAMESPACE="bank"
BANK_TRUTH="$BANK/ground_truth.yaml"
SONNET="claude-sonnet-5-5"
SEEDS="1 2 3"
HARDENED_SEEDS="1 2 3"
BANK_SEEDS="1 2"
# The observe server lab/dev.sh runs for the runs without a model reads both apps.
export ALLOWED_NAMESPACES="$NAMESPACE,$BANK_NAMESPACE"
DEADLINE="${DEADLINE:-08:00}"
FINISH_MIN="${FINISH_MIN:-15}"          # switching back, the memory and the scores
WATCH_UNTIL="${WATCH_UNTIL:-01:00}"
MAX_AGENT_FAILURES=3
AGENT_PAUSE_MIN="${AGENT_PAUSE_MIN:-30}"
ESTIMATE_PCT="${ESTIMATE_PCT:-100}"     # for testing the deadline with short steps
MIN_FREE_KB=$((1500 * 1024))            # to start the night
STOP_FREE_KB=$((700 * 1024))            # to go on
SETTLE_S="${SETTLE_S:-90}"              # after the app is healthy, before the next step
POLL_S="${POLL_S:-15}"                  # how often a model run's Job is checked
STAMP="${STAMP:-$(date +%Y%m%d_%H%M)}"
LOG_DIR="${LOG_DIR:-$HOME/chaos-night/$STAMP}"
# The lab's scripts run the code from this folder with the packages of .venv (made once:
# python3 -m venv .venv && .venv/bin/pip install kubernetes mcp 'psycopg[binary]' pyyaml pgvector).
PYTHON="${PYTHON:-$( [ -x "$REPO_DIR/.venv/bin/python" ] && echo "$REPO_DIR/.venv/bin/python" || echo python3 )}"
export PYTHON
PYTHON_SCORE="$REPO_DIR/.venv/bin/python"
SCORE_FILE="${SCORE_FILE:-score.md}"

STOP=0
FORCE=0
APP="weak"               # which app is in the cluster
CURRENT_MEMORY=""         # the table this series' memory is saved to when it ends
CURRENT_NAMESPACE=""      # the namespace whose memory that is
FINAL_MEMORY=""           # the table put back into knowledge_chunks at the end
AGENT_FAILURES=0
NO_AGENTS_UNTIL=0         # model runs are skipped until then
STEP_NO=0
PLANNED=18
NIGHT_START=$SECONDS

log() { echo "$(date '+%F %T') $*" | tee -a "$LOG_DIR/night.log"; }
die() { log "ERROR: $*"; exit 1; }

# An HH:MM as seconds since the epoch, the next time it comes (tonight's 01:00 is tomorrow's date).
next_time() {
  local at; at="$(date -d "today $1" +%s)"
  [ "$at" -gt "$(date +%s)" ] || at=$((at + 86400))
  echo "$at"
}
# Fixed when the script starts, so the deadline does not move to the next day once it has passed.
DEADLINE_AT="$(next_time "$DEADLINE")"
WATCH_UNTIL_AT="$(next_time "$WATCH_UNTIL")"

# SQL in the Postgres pod, with the pod's own credentials: the password never leaves it.
sql() {
  kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" exec -i "$PG_POD" -c postgres -- sh -c \
    'PGPASSWORD="$POSTGRES_PASSWORD" psql -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -qAt' <<< "$1"
}

on_interrupt() {
  if [ "$STOP" -eq 0 ]; then
    STOP=1
    log "Ctrl+C: stopping after the current step, then putting the weak app and the memory back (Ctrl+C again to exit now)"
  else
    FORCE=1
    log "Ctrl+C twice: exiting now. Still running: $(jobs -p | tr '\n' ' ')"
    log "Still to do by hand: the app in the cluster is '$APP'; the series table is '${CURRENT_MEMORY:-none}', the memory to put back is '${FINAL_MEMORY:-none}'"
    exit 130
  fi
}

# Runs a command with Ctrl+C ignored, its output to the step's log and to the terminal, and waits for
# it; a Ctrl+C while waiting only sets STOP. Returns the command's exit status.
run_child() {
  local out="$1"; shift
  ( trap '' INT TERM; "$@" < /dev/null 2>&1 | tee -a "$out" ) &
  local pid=$! rc=0
  while true; do
    wait "$pid"; rc=$?
    kill -0 "$pid" 2>/dev/null || break
  done
  return "$rc"
}

last_run() { sql "SELECT coalesce(max(id), 0) FROM runs" 2>/dev/null || echo "?"; }
pending_undos() { sql "SELECT count(*) FROM undo_actions WHERE status = 'pending'"; }
free_kb() { df --output=avail -k "$HOME" | tail -1; }
minutes_left() { echo $(( (DEADLINE_AT - $(date +%s)) / 60 )); }

banner() {
  local name="$1" estimate="$2" what="$3" elapsed=$(( (SECONDS - NIGHT_START) / 60 ))
  local line
  line="$(printf 'step %d of about %d | %s | app %s | memory %s | night %dh%02dm | %d min to %s' \
    "$STEP_NO" "$PLANNED" "$name" "$APP" "${CURRENT_MEMORY##*_}" $((elapsed / 60)) $((elapsed % 60)) \
    "$(minutes_left)" "$DEADLINE")"
  {
    echo
    echo "================================================================================"
    echo "$line"
    echo "$what (about $estimate min)"
    echo "================================================================================"
  } | tee -a "$LOG_DIR/night.log"
  printf '%s\n%s\nstarted %s\n' "$line" "$what" "$(date '+%T')" > "$LOG_DIR/status"
}

# One step of the night, recorded in steps.tsv with its times and the run it made, so a verdict can be
# put beside the machine's load. It starts only if its estimate fits before the deadline.
do_step() {
  local name="$1" estimate="$2" what="$3"; shift 3
  [ "$STOP" -eq 0 ] || return 1
  if [ "$1" = agent_run ] && [ "$(date +%s)" -lt "$NO_AGENTS_UNTIL" ]; then
    log "skipped $name: model runs are paused until $(date -d "@$NO_AGENTS_UNTIL" '+%T')"
    printf '%s\t%s\t%s\t%s\t%s\n' "$(date -Is)" "$(date -Is)" "$name" "skipped" "-" >> "$LOG_DIR/steps.tsv"
    return 1
  fi
  # Going back to the weak app is never skipped: everything after it, and the morning, need it.
  if [ "$name" != to-weak ] && [ $(( $(date +%s) + estimate * 60 * ESTIMATE_PCT / 100 )) -gt $(( DEADLINE_AT - FINISH_MIN * 60 )) ]; then
    log "skipped $name: about $estimate min, and only $(minutes_left) min are left to $DEADLINE"
    printf '%s\t%s\t%s\t%s\t%s\n' "$(date -Is)" "$(date -Is)" "$name" "skipped" "-" >> "$LOG_DIR/steps.tsv"
    return 1
  fi
  if [ "$(free_kb)" -lt "$STOP_FREE_KB" ]; then
    log "the disk is almost full ($(free_kb) KB free): stopping the night"; STOP=1; return 1
  fi
  STEP_NO=$((STEP_NO + 1))
  local out start rc before run
  out="$LOG_DIR/$(printf '%02d' "$STEP_NO")-$name.log"
  start="$(date -Is)"
  before="$(last_run)"
  banner "$name" "$estimate" "$what"
  "$@" "$out"; rc=$?
  # The run this step made, if it made one: a step that switches apps or fails early makes none, and a
  # run of pending undos (model undo) is not the step's run.
  run=""
  [[ "$before" =~ ^[0-9]+$ ]] && run="$(sql "SELECT id FROM runs WHERE id > $before AND model <> 'undo' ORDER BY id LIMIT 1")"
  printf '%s\t%s\t%s\t%s\t%s\n' "$start" "$(date -Is)" "$name" "$([ "$rc" -eq 0 ] && echo ok || echo "failed($rc)")" "${run:--}" \
    >> "$LOG_DIR/steps.tsv"
  log "$name: $([ "$rc" -eq 0 ] && echo "done" || echo "FAILED ($rc), see $out")${run:+, run $run}"
  # After any step, the next one starts only on a healthy lab.
  healthy "$out" || { log "the lab is not healthy after $name, see $out: stopping the night"; STOP=1; }
  return "$rc"
}

# Every node schedulable and without a chaos taint, every workload ready, no pending undo (run at once
# if there are), then a pause so the machine settles after the pods that just started. Both apps run
# in the cluster all night, so both must be healthy.
healthy() {
  local out="$1" tries
  for tries in $(seq 1 20); do
    local bad pending
    bad="$(kubectl --context "$CONTEXT" get nodes -o json | jq -r '.items[] | select(
      .spec.unschedulable == true
      or any(.spec.taints[]?; .key | startswith("chaos-agent.io/"))
      or any(.status.conditions[]; .type == "Ready" and .status != "True")) | .metadata.name')"
    pending="$(pending_undos)"
    if [ "$pending" != "0" ]; then
      echo "$(date '+%T') pending undos: $pending; running them now" >> "$out"
      undo_now "$out"
      continue
    fi
    if [ -z "$bad" ] && TIMEOUT=60 "$SCRIPT_DIR/health-check.sh" "$NAMESPACE" >> "$out" 2>&1 \
        && TIMEOUT=60 "$SCRIPT_DIR/health-check.sh" "$BANK_NAMESPACE" >> "$out" 2>&1; then
      sleep "$SETTLE_S"
      return 0
    fi
    echo "$(date '+%T') not healthy yet (try $tries); nodes: ${bad:-ok}" >> "$out"
    sleep 30
  done
  return 1
}

dev_up() { "$SCRIPT_DIR/dev.sh" up >> "$1" 2>&1 && eval "$("$SCRIPT_DIR/dev.sh" env)"; }

# The undos a stopped run left pending, run now instead of at the next run's start.
undo_now() {
  local out="$1"
  dev_up "$out" || return 1
  run_child "$out" "$PYTHON" "$REPO_DIR/eval/baseline.py" undo > /dev/null
}

rolled_out() {
  local out="$1" deployment
  for deployment in $(kubectl --context "$CONTEXT" -n "$NAMESPACE" get deployments -o name); do
    kubectl --context "$CONTEXT" -n "$NAMESPACE" rollout status "$deployment" --timeout=10m >> "$out" 2>&1 || return 1
  done
}

# If the hardened app does not come up (3 replicas of everything may not fit), the weak app goes back.
to_hardened() {
  local out="$1"
  kubectl --context "$CONTEXT" apply -k "$HARDENED" --dry-run=server >> "$out" 2>&1 || return 1
  APP="hardened"
  if kubectl --context "$CONTEXT" apply -k "$HARDENED" >> "$out" 2>&1 && rolled_out "$out"; then
    return 0
  fi
  echo "$(date '+%T') the hardened app did not come up; pods not running:" >> "$out"
  kubectl --context "$CONTEXT" -n "$NAMESPACE" get pods --no-headers | awk '$3 != "Running"' >> "$out"
  to_weak "$out"
  return 1
}

to_weak() {
  local out="$1"
  kubectl --context "$CONTEXT" apply -k "$WEAK" >> "$out" 2>&1 || return 1
  kubectl --context "$CONTEXT" -n "$NAMESPACE" delete pdb -l chaos-lab/hardened=true --ignore-not-found >> "$out" 2>&1 || return 1
  APP="weak"
  rolled_out "$out"
}

# Moves a namespace's memory into a new table of its own (a CREATE without IF NOT EXISTS, so a table is
# never filled twice), leaving knowledge_chunks empty for the namespace.
save_memory() {
  local table="$1" out="$2" namespace="${3:-$NAMESPACE}"
  sql "BEGIN;
       CREATE TABLE $table (LIKE knowledge_chunks);
       INSERT INTO $table SELECT * FROM knowledge_chunks WHERE namespace = '$namespace';
       DELETE FROM knowledge_chunks WHERE namespace = '$namespace';
       COMMIT;
       SELECT '$table: ' || count(*) || ' rows' FROM $table;" >> "$out" 2>&1
}

restore_memory() {
  local table="$1" out="$2"
  sql "INSERT INTO knowledge_chunks OVERRIDING SYSTEM VALUE SELECT * FROM $table ON CONFLICT DO NOTHING;
       SELECT 'knowledge_chunks: ' || count(*) || ' rows' FROM knowledge_chunks WHERE namespace = '$NAMESPACE';" >> "$out" 2>&1
}

# A series of runs on one namespace (the weak app's by default), its memory from empty.
start_series() {
  CURRENT_MEMORY="knowledge_chunks_night_${STAMP}_$1"
  CURRENT_NAMESPACE="${2:-$NAMESPACE}"
}

end_series() {
  local out="$1"
  [ -n "$CURRENT_MEMORY" ] || return 0
  save_memory "$CURRENT_MEMORY" "$out" "$CURRENT_NAMESPACE" && CURRENT_MEMORY=""
}

# One progress line of a model run, from the database: its steps, experiments and verdicts so far.
progress() {
  sql "SELECT 'run ' || $1 || ': step ' || coalesce(max(step), 0) || ', experiments ' ||
         count(*) FILTER (WHERE name = 'run_experiment' AND output ? 'verdict') || ' (' ||
         coalesce(string_agg(output->>'verdict', ' ' ORDER BY step) FILTER (WHERE name = 'run_experiment' AND output ? 'verdict'), '') || ')'
       FROM steps WHERE run_id = $1" 2>/dev/null
}

# A model run: a Job from the chart's CronJob, watched live until WATCH_UNTIL, stopped and undone if it
# is still going at the deadline. It counts as a failure if the Job fails or the run ran no experiment.
# Called with the model, optionally the app (a folder of lab/apps, boutique by default), and the log.
agent_run() {
  local model="$1" app="boutique" out="${*: -1}"
  [ "$#" -lt 3 ] || app="$2"
  local before job="" run="" watch="" starter
  before="$(last_run)"
  ( trap '' INT TERM; exec env MODEL="$model" APP="$app" "$SCRIPT_DIR/run-agent.sh" ) < /dev/null >> "$out" 2>&1 &
  starter=$!
  for _ in $(seq 1 60); do
    job="$(grep -o 'job run-[0-9-]*' "$out" | tail -1 | cut -d' ' -f2)"
    [ -n "$job" ] && break
    kill -0 "$starter" 2>/dev/null || break
    sleep 2
  done
  if [ -z "$job" ]; then
    log "the Job did not start, see $out"; kill "$starter" 2>/dev/null; agent_failed; return 1
  fi
  local stop_at=$(( DEADLINE_AT - FINISH_MIN * 60 )) watch_until="$WATCH_UNTIL_AT" next_line=0 status=""
  [ "$watch_until" -lt "$stop_at" ] || watch_until=0
  while true; do
    if [ -z "$run" ]; then
      run="$(sql "SELECT id FROM runs WHERE id > $before ORDER BY id LIMIT 1")"
      if [ -n "$run" ] && [ "$(date +%s)" -lt "$watch_until" ]; then
        ( trap '' INT TERM; INTERVAL=5 exec "$SCRIPT_DIR/watch-run.sh" "$run" ) < /dev/null 2>&1 | tee -a "$out" &
        watch=$!
      fi
    fi
    status="$(kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" get job "$job" \
      -o jsonpath='{.status.succeeded}/{.status.failed}' 2>/dev/null)"
    case "$status" in 1/*|*/1) break ;; esac
    if [ "$(date +%s)" -ge "$stop_at" ]; then
      log "run ${run:-?} is still going at the deadline: stopping it and undoing its change"
      kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" delete job "$job" --wait=true --timeout=120s >> "$out" 2>&1
      sleep 10
      undo_now "$out"
      status="stopped"
      break
    fi
    if [ -n "$run" ] && [ -z "$watch" ] && [ "$(date +%s)" -ge "$next_line" ]; then
      log "  $(progress "$run")"
      next_line=$(( $(date +%s) + 300 ))
    fi
    if [ -n "$watch" ] && [ "$(date +%s)" -ge "$watch_until" ]; then
      kill "$watch" 2>/dev/null; watch=""
      log "  live view off after $WATCH_UNTIL, a progress line every 5 minutes from now"
    fi
    sleep "$POLL_S"
  done
  sleep 5
  [ -n "$watch" ] && kill "$watch" 2>/dev/null
  kill "$starter" 2>/dev/null
  wait "$starter" 2>/dev/null
  # What the run was: the model it used and how many experiments it judged.
  local used experiments
  used="$(sql "SELECT model FROM runs WHERE id = ${run:-0}")"
  experiments="$(sql "SELECT count(*) FROM steps WHERE run_id = ${run:-0} AND name = 'run_experiment' AND output->>'verdict' IN ('broke', 'withstood', 'inconclusive')")"
  log "  run ${run:-?}: job ${status:-?}, model ${used:-?}, $experiments experiments; $(progress "${run:-0}")"
  if [ -n "$used" ] && [ "$used" != "$model" ]; then
    log "ERROR: run $run used $used, not $model: no more model runs tonight"; NO_AGENTS_UNTIL=$((DEADLINE_AT + 86400)); return 1
  fi
  if [[ "$status" != 1/* ]] || [ "${experiments:-0}" -eq 0 ]; then
    kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" logs "job/$job" --tail=30 >> "$out" 2>&1
    agent_failed; return 1
  fi
  AGENT_FAILURES=0
}

agent_failed() {
  AGENT_FAILURES=$((AGENT_FAILURES + 1))
  if [ "$AGENT_FAILURES" -ge "$MAX_AGENT_FAILURES" ]; then
    NO_AGENTS_UNTIL=$(( $(date +%s) + AGENT_PAUSE_MIN * 60 ))
    log "ERROR: $AGENT_FAILURES model runs failed in a row: model runs paused until $(date -d "@$NO_AGENTS_UNTIL" '+%T'), then one is tried again (the runs without a model go on)"
  fi
}

# A run without a model (eval/baseline.py), its experiments printed as they end.
fixed_run() {
  local out="${*: -1}"
  dev_up "$out" || { echo "lab/dev.sh up failed" >> "$out"; return 1; }
  # -u: every experiment is printed as it ends, not when the run's output fills a buffer.
  run_child "$out" "$PYTHON" -u "$REPO_DIR/eval/baseline.py" "${@:1:$#-1}"
}

start_load_log() {
  vmstat -t 5 > "$LOG_DIR/vmstat.log" 2>&1 &
  LOAD_PIDS="$!"
  (
    while true; do
      echo "== $(date -Is)"
      # shellcheck disable=SC2046  # one argument per container name
      docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}' \
        $(docker ps --format '{{.Names}}' | grep '^chaos-lab-') 2>&1
      sleep 25
    done
  ) > "$LOG_DIR/docker-stats.log" 2>&1 &
  LOAD_PIDS="$LOAD_PIDS $!"
}

# One table: the runs the steps whose names match made, against that app's ground truth.
score_series() {
  local title="$1" pattern="$2" truth="$3" out="$4" runs
  runs="$(awk -F'\t' -v p="$pattern" '$3 ~ p && $5 ~ /^[0-9]+$/ {print $5}' "$LOG_DIR/steps.tsv" | tr '\n' ' ')"
  [ -n "$runs" ] || return 0
  printf '## %s\n\n' "$title" >> "$LOG_DIR/$SCORE_FILE"
  # shellcheck disable=SC2086  # one argument per run
  if (cd "$REPO_DIR" && "$PYTHON_SCORE" eval/score.py $runs --ground-truth "$truth") >> "$LOG_DIR/$SCORE_FILE" 2>> "$out"; then
    printf '\n' >> "$LOG_DIR/$SCORE_FILE"
  else
    log "ERROR: scoring $title (runs $runs) failed, see $out"
  fi
}

# Every app of the night in a table of its own, the random runs beside Sonnet's, against its ground truth.
score_night() {
  local out="$1"
  dev_up "$out"
  : > "$LOG_DIR/$SCORE_FILE"
  score_series "The weak app: random (seeds $SEEDS), then Sonnet with memory from empty" '^weak-(random|sonnet)-' "$WEAK_TRUTH" "$out"
  score_series "The hardened app, the control group: random (seeds $HARDENED_SEEDS), then Sonnet" '^hardened-(random|sonnet)-' "$HARDENED_TRUTH" "$out"
  score_series "The bank: Sonnet, then random (no answer key yet: every broke is to review)" '^bank-' "$BANK_TRUTH" "$out"
  log "scores in $LOG_DIR/$SCORE_FILE"
}

# Whatever happened, the night ends with the weak app in the cluster and the memory put back.
finish() {
  local out="$LOG_DIR/99-finish.log"
  trap '' INT
  [ "$FORCE" -eq 0 ] || return
  log "finishing: the weak app, the memory and the scores"
  [ "$(pending_undos)" = "0" ] || undo_now "$out"
  if [ "$APP" != "weak" ]; then
    if [ "$(pending_undos)" = "0" ]; then
      to_weak "$out" && healthy "$out" || log "ERROR: going back to the weak app failed, see $out"
    else
      log "ERROR: undos still pending; not switching apps. The app in the cluster is still '$APP'"
    fi
  fi
  end_series "$out" || log "ERROR: saving the memory of the series failed, see $out"
  if [ -n "$FINAL_MEMORY" ]; then
    restore_memory "$FINAL_MEMORY" "$out" && log "memory: $FINAL_MEMORY is back in knowledge_chunks" \
      || log "ERROR: putting the memory back failed, see $out"
  fi
  if [ -s "$LOG_DIR/steps.tsv" ] && [ -x "$PYTHON_SCORE" ]; then
    score_night "$out"
  fi
  # shellcheck disable=SC2086
  kill ${LOAD_PIDS:-} 2>/dev/null
  printf 'night over at %s\n' "$(date '+%T')" >> "$LOG_DIR/status"
  log "night over. Steps: $LOG_DIR/steps.tsv"
  [ -s "$LOG_DIR/steps.tsv" ] && column -t -s $'\t' "$LOG_DIR/steps.tsv" | tee -a "$LOG_DIR/night.log"
}

check() {
  local ok=1
  need() { if ! "$@" >/dev/null 2>&1; then echo "FAIL: $*"; ok=0; else echo "ok:   $*"; fi; }
  for tool in kubectl jq docker vmstat python3 column; do need command -v "$tool"; done
  need [ "$(kubectl config current-context)" = "$CONTEXT" ]
  need [ "$(free_kb)" -ge "$MIN_FREE_KB" ]
  need [ -n "$(next_time "$DEADLINE")" ]
  # Without the zone file, date falls back to UTC without a word, and the deadline moves by hours.
  need [ -e "/usr/share/zoneinfo/$TZ" ]
  need kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" get secret "$RELEASE-anthropic"
  # run-agent.sh sets the model through the CronJob's CHAOS_MODEL; without it every run would use one model.
  need [ "$(kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" get cronjob "$RELEASE-orchestrator" -o json \
    | jq '[.spec.jobTemplate.spec.template.spec.containers[0].env[] | select(.name == "CHAOS_MODEL")] | length')" = "1" ]
  need [ -z "$(kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" get jobs -o json | jq -r '.items[] | select((.status.active // 0) > 0) | .metadata.name')" ]
  # Every part of the product is up: the three servers and Postgres.
  need kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" rollout status deploy "$RELEASE-mcp-observe" "$RELEASE-mcp-probe" "$RELEASE-mcp-disrupt" --timeout=30s
  need kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" rollout status statefulset "$RELEASE-postgresql" --timeout=30s
  # The orchestrator image is on the control-plane, where the Job runs. containerd names an image loaded
  # without a registry docker.io/library/<name>, so any tag ending in /<image> is the same image.
  local image
  image="$(kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" get cronjob "$RELEASE-orchestrator" -o jsonpath='{.spec.jobTemplate.spec.template.spec.containers[0].image}')"
  need sh -c "docker exec chaos-lab-control-plane crictl images -o json | jq -e --arg i '$image' '[.images[].repoTags[]] | any(. == \$i or endswith(\"/\" + \$i))'"
  need sql "SELECT 1"
  # Chaos Mesh, and the disrupt server offering faults (mcp.levels.disrupt.faults in the chart values).
  for crd in networkchaos stresschaos podchaos timechaos; do need kubectl --context "$CONTEXT" get crd "$crd.chaos-mesh.org"; done
  need [ "$(kubectl --context "$CONTEXT" -n "$SYSTEM_NAMESPACE" get deploy "$RELEASE-mcp-disrupt" -o json \
    | jq -r '.spec.template.spec.containers[0].env[] | select(.name == "FAULTS") | .value')" = "true" ]
  need [ "$(pending_undos)" = "0" ]
  need [ "$(sql "SELECT count(*) FROM runs WHERE status = 'running'")" = "0" ]
  # Going back to the weak app removes the hardened fields only if the app was applied with kubectl apply.
  need [ -n "$(kubectl --context "$CONTEXT" -n "$NAMESPACE" get deployment frontend -o jsonpath='{.metadata.annotations.kubectl\.kubernetes\.io/last-applied-configuration}')" ]
  need kubectl --context "$CONTEXT" apply -k "$HARDENED" --dry-run=server
  need "$PYTHON" -c "import kubernetes, mcp, psycopg, yaml"
  need "$PYTHON_SCORE" -c "import psycopg, yaml"
  need [ -f "$HARDENED_TRUTH" ]
  need [ -f "$BANK_TRUTH" ]
  need "$PYTHON_SCORE" -c "import sys; sys.path[:0] = ['$REPO_DIR/eval', '$REPO_DIR/orchestrator']; import score; [score.load_ground_truth(p) for p in ('$WEAK_TRUTH', '$HARDENED_TRUTH', '$BANK_TRUTH')]; assert '$SONNET' in score.PRICES"
  need env TIMEOUT=30 "$SCRIPT_DIR/health-check.sh" "$NAMESPACE"
  need env TIMEOUT=30 "$SCRIPT_DIR/health-check.sh" "$BANK_NAMESPACE"
  need "$SCRIPT_DIR/dev.sh" up
  echo "memory rows now: $(sql "SELECT namespace || ' ' || count(*) FROM knowledge_chunks GROUP BY namespace" | tr '\n' ' ')"
  echo "last run: $(last_run)"
  echo "machine memory (MB): $(free -m | awk '/^Mem:/ {print $7 " available of " $2}')"
  # The hardened app runs 3 replicas of every service: what it asks of the nodes.
  kubectl --context "$CONTEXT" kustomize "$HARDENED" | python3 -c '
import sys, yaml
cpu = mem = 0.0
def q(v, m):
    v = str(v)
    for s, f in (("m", 0.001), ("Ki", 2**10), ("Mi", 2**20), ("Gi", 2**30)):
        if v.endswith(s): return float(v[:-len(s)]) * f / m
    return float(v) / m
for d in yaml.safe_load_all(sys.stdin):
    if d and d.get("kind") == "Deployment":
        n = d["spec"].get("replicas", 1)
        for c in d["spec"]["template"]["spec"]["containers"]:
            r = (c.get("resources") or {}).get("requests") or {}
            cpu += n * q(r.get("cpu", 0), 1); mem += n * q(r.get("memory", 0), 2**20)
print(f"the hardened app requests {cpu:.1f} CPU and {mem:.0f} MiB")'
  echo "the night: until $DEADLINE $TZ ($(minutes_left) min from now), live view until $WATCH_UNTIL"
  [ "$ok" -eq 1 ] && echo "ready for the night" || { echo "not ready"; return 1; }
}

begin() {
  mkdir -p "$LOG_DIR"
  trap on_interrupt INT TERM
  trap finish EXIT
  log "checking the lab before the night"
  # Undos an earlier run left pending are run first: the check requires none.
  [ "$(pending_undos)" = "0" ] || undo_now "$LOG_DIR/00-undo.log"
  check > "$LOG_DIR/00-check.log" 2>&1 || die "the check failed, see $LOG_DIR/00-check.log"
  start_load_log
  log "night $STAMP, after run $(last_run), until $DEADLINE; logs in $LOG_DIR"
}

night() {
  begin

  # The memory as it is now, built by the old judge, kept apart for the whole night.
  start_series before
  FINAL_MEMORY="$CURRENT_MEMORY"
  end_series "$LOG_DIR/00-memory.log" || die "saving the memory failed, see $LOG_DIR/00-memory.log"

  # 1. The weak app: random, then Sonnet with memory from empty; this series' memory is what the night leaves.
  start_series sonnet
  FINAL_MEMORY="$CURRENT_MEMORY"
  for seed in $SEEDS; do
    do_step "weak-random-$seed" 35 "Weak app, no model: 15 changes drawn at random by seed $seed from the agent's toolbox" fixed_run random --seed "$seed"
  done
  for i in 1 2 3; do
    do_step "weak-sonnet-$i" 40 "Weak app, Sonnet run $i of 3, remembering the Sonnet runs before it" agent_run "$SONNET"
  done
  [ "$STOP" -eq 0 ] || return
  end_series "$LOG_DIR/memory-sonnet.log" || { STOP=1; return; }

  # 2. The control group, with its own memory. If it cannot come up, the night goes on with the bank.
  start_series hardened
  if do_step to-hardened 12 "Switch to boutique-hardened: 3 replicas, zone spread, PDBs, preStop" to_hardened; then
    for seed in $HARDENED_SEEDS; do
      do_step "hardened-random-$seed" 35 "Hardened app, no model: 15 changes drawn at random by seed $seed" fixed_run random --seed "$seed"
    done
    for i in 1 2 3; do
      do_step "hardened-sonnet-$i" 40 "Hardened app, Sonnet run $i of 3, remembering the hardened runs before it" agent_run "$SONNET"
    done
  else
    log "the hardened app did not come up: going back to the weak app and on with the night"
  fi
  [ "$STOP" -eq 0 ] || return
  end_series "$LOG_DIR/memory-hardened.log" || { STOP=1; return; }
  if [ "$APP" = "hardened" ]; then
    do_step to-weak 12 "Back to the weak app (lab/apps/boutique), PDBs deleted" to_weak || { [ "$APP" = "weak" ] || STOP=1; }
  fi
  [ "$STOP" -eq 0 ] && [ "$APP" = "weak" ] || return

  # 3. The bank, another application with no change to the code: its memory from empty, and what the
  # night leaves in its namespace (the memory it had before is kept in a table).
  # A series name is part of a table name, so no hyphen in it.
  start_series bank_before "$BANK_NAMESPACE"
  end_series "$LOG_DIR/memory-bank-before.log" || { STOP=1; return; }
  for i in 1 2; do
    do_step "bank-sonnet-$i" 33 "Bank, Sonnet run $i of 2, remembering the bank runs before it" agent_run "$SONNET" bank
  done
  for seed in $BANK_SEEDS; do
    do_step "bank-random-$seed" 28 "Bank, no model: 15 changes drawn at random by seed $seed" fixed_run random --seed "$seed" --app-dir "$BANK"
  done
}

# Sonnet again on both Boutique apps, after a change to the prompt, the random runs of a night kept as
# they are (the prompt does not touch them): the hardened app first, then the weak one, each with its
# memory from empty. The memory as it was is put back at the end unless the weak series ran, whose
# memory is then left, as a night leaves it.
sonnet_again() {
  PLANNED=8
  begin
  start_series before
  FINAL_MEMORY="$CURRENT_MEMORY"
  end_series "$LOG_DIR/00-memory.log" || die "saving the memory failed, see $LOG_DIR/00-memory.log"

  start_series hardened_again
  if do_step to-hardened 12 "Switch to boutique-hardened: 3 replicas, zone spread, PDBs, preStop" to_hardened; then
    for i in 1 2 3; do
      do_step "hardened-sonnet-$i" 40 "Hardened app, Sonnet run $i of 3 with the new prompt, remembering the ones before it" agent_run "$SONNET"
    done
  fi
  [ "$STOP" -eq 0 ] || return
  end_series "$LOG_DIR/memory-hardened-again.log" || { STOP=1; return; }
  if [ "$APP" = "hardened" ]; then
    do_step to-weak 12 "Back to the weak app (lab/apps/boutique), PDBs deleted" to_weak || { [ "$APP" = "weak" ] || STOP=1; }
  fi
  [ "$STOP" -eq 0 ] && [ "$APP" = "weak" ] || return

  start_series sonnet_again
  FINAL_MEMORY="$CURRENT_MEMORY"
  for i in 1 2 3; do
    do_step "weak-sonnet-$i" 40 "Weak app, Sonnet run $i of 3 with the new prompt, remembering the ones before it" agent_run "$SONNET"
  done
}

# On a laptop, keep it awake while the eval runs. Where inhibiting is not allowed (the lab machine has
# no login session: "Access denied"), go on without it rather than stop.
awake() {
  if [ -z "${EVAL_NIGHT_INHIBITED:-}" ] && systemd-inhibit --what=sleep:idle --who=chaos-agent --why=check true >/dev/null 2>&1; then
    EVAL_NIGHT_INHIBITED=1 exec systemd-inhibit --what=sleep:idle --who=chaos-agent --why="overnight eval" "$0" "$1"
  fi
}

case "${1:-}" in
  check) mkdir -p "$LOG_DIR" && check ;;
  score)
    [ -n "${2:-}" ] && [ -s "$2/steps.tsv" ] || { echo "usage: $0 score <night log folder with steps.tsv>" >&2; exit 2; }
    LOG_DIR="$(cd "$2" && pwd)"
    SCORE_FILE="score-$(date +%H%M).md"
    score_night "$LOG_DIR/score.log" ;;
  run) awake run; night ;;
  sonnet) awake sonnet; sonnet_again ;;
  *) echo "usage: $0 check | run | sonnet | score <log folder>" >&2; exit 2 ;;
esac

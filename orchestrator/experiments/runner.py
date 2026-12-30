"""Running one experiment: check it against the RoE, measure a baseline, make the change with a snapshot
written first, measure through it, restore, and judge. The model plans; this code executes."""
import asyncio
import json
import time
import uuid

from storage import db
from experiments import judge
from experiments import load
from experiments import node_failure
import config
import tools_client

RUN_EXPERIMENT_NAME = "run_experiment"
ACTIONS = ["patch", "delete_pod", "node_failure", "fault", "load"]
# What can be combined into one experiment (second_change): changes to workloads, not a node failure.
COMBINABLE = ["patch", "delete_pod", "fault"]
# The faults Chaos Mesh runs (ADR-0015), and the kind of object each is.
FAULTS = {"network": "chaos-mesh.org/NetworkChaos", "stress": "chaos-mesh.org/StressChaos",
          "pod": "chaos-mesh.org/PodChaos", "time": "chaos-mesh.org/TimeChaos"}

MEASURE = "probe__measure_journeys"
SNAPSHOT = "disrupt__snapshot_resource"
PATCH = "disrupt__patch_resource"
RESTORE = "disrupt__restore_snapshot"
DELETE_POD = "disrupt__delete_pod"
CREATE_FAULT = "disrupt__create_fault"
DELETE_FAULT = "disrupt__delete_fault"
FAULT_TOOLS = {CREATE_FAULT, DELETE_FAULT}

# Every server tool an experiment needs; run_experiment is offered only when all of them are loaded.
EXPERIMENT_TOOLS = {MEASURE, SNAPSHOT, PATCH, RESTORE, DELETE_POD}

# The timings and the rate of every measurement come from target.yaml (measurement), loaded by run_config.


NODE_FAILURE_TEXT = (
    " node_failure (a node, or every node of a zone, taken down: mode drain cordons it and evicts its "
    "pods as an upgrade or a scale-down would, respecting PodDisruptionBudgets; mode lost cordons it and "
    "removes every pod at once, as when a node dies; it is restored after restore_after_s, and recovery "
    "is counted from the action, since the pods must be rescheduled elsewhere while the node is down; "
    "the result lists the evictions and placement_events: nodes that joined or left, for example from "
    "an autoscaler, and workloads whose running or pending pods or nodes changed). In a cluster with an "
    "autoscaler, restore_after_s must leave time for a new node to join.")


FAULT_TEXT = (
    " fault (run by Chaos Mesh in the pods of one workload while it keeps running unchanged, removed after "
    "restore_after_s; fault and params: network with action delay {latency, jitter}, loss {loss: percent}, "
    "partition, bandwidth {rate_kbps}, corrupt or duplicate {percent}, and to: another workload, to limit it "
    "to the traffic to that one (a dependency slow or cut off for this caller only); stress {cpu_workers, "
    "cpu_load, memory_workers, memory_mb} (load inside the pods, without the rollout a resource patch makes); "
    "pod with action failure (the pods stay unavailable and are not replaced) or container_kill (the process "
    "dies and restarts in place); time {offset: +1h, -30m} (the pods' clock moved, for tokens and "
    "certificates that expire); every fault takes pods: all or one).")

SECOND_CHANGE_TEXT = (
    " second_change: a second change, of type {types}, made right after the first and restored "
    "with it, for failures that come together (a dependency slow while a pod of the caller restarts). Use "
    "it once a single change has held, to find out whether two together break what each one alone does not.")


LOAD_TEXT = (
    " load (nothing is changed: every journey the rules allow gets more and more new users, all of them at once "
    "whatever you put in journeys, in steps from the normal rate up to {top} new users a second per journey, "
    "stopping at the first step that breaks; then the normal rate again, to see whether it recovers. broke means "
    "it broke at or below the expected peak of {peak}; withstood means it held the peak, and "
    "broke_at_users_per_second is then its limit, above what is expected. In its timeline, | separates the rates).")
UNDER_LOAD_TEXT = (
    " users_per_second runs any other experiment under more traffic than normal, up to {top} new users a second per "
    "journey: a pod lost at a busy hour. Use a rate a load experiment held, or a break may be the load's alone.")


def load_allowed(roe, target):
    """Whether a run may offer load experiments: the RoE allows a rate above the normal one, and the
    application team wrote the peak it expects, without which a broken step says nothing. A peak below the
    normal rate was already passed by every steady check, so there is nothing to test."""
    normal, peak = target["measurement"]["new_users_per_second"], target["load"]["expected_peak_users_per_second"]
    return roe["max_load_users_per_second"] > normal and peak is not None and peak >= normal


def run_experiment_tool(namespaces, journey_names, node_actions="none", faults=False, top=0, peak=None):
    """The run_experiment tool for one run, with the run's namespaces and the profile's journeys as enums.
    node_failure is offered only when the RoE allows node actions and the node tools are loaded; fault only
    when the fault tools are loaded; load only with a peak, and users_per_second only with a top (the highest
    rate the RoE allows, 0 for none)."""
    actions = [a for a in ACTIONS if (a != "node_failure" or node_actions != "none") and (a != "fault" or faults)
               and (a != "load" or (top and peak))]
    modes = node_failure.MODES if node_actions == "whole_node" else ["drain"]
    combinable = "patch, delete_pod or fault" if faults else "patch or delete_pod"
    return {
        "name": RUN_EXPERIMENT_NAME,
        "description": (
            "Run one chaos experiment and get its measured result. The orchestrator checks that the system "
            "is steady, makes the change, keeps measuring the journeys you chose, restores the change after "
            "restore_after_s seconds, and judges the result against the steady state: broke, withstood or "
            "inconclusive. If the system does not get steady before the change, nothing is changed and the "
            "experiment is not counted: not_run. inconclusive means the change was made and "
            "counted, but a journey was not steady in the seconds just before it, so the result cannot be "
            "judged; its before_action timeline shows those seconds. "
            "Actions: patch (a strategic merge patch on any object in scope; it is snapshotted first and "
            "restored after restore_after_s), delete_pod (one running pod of a workload; its controller replaces "
            "it, nothing is restored)" + (NODE_FAILURE_TEXT if node_actions != "none" else ".") +
            (FAULT_TEXT if faults else "") + SECOND_CHANGE_TEXT.format(types=combinable) +
            (LOAD_TEXT.format(top=top, peak=peak) if "load" in actions else "") +
            (UNDER_LOAD_TEXT.format(top=top) if top else "") +
            " The timeline has one character per second: . ok, s slow, x failed, "
            "_ no answer, | the action and the restore."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "hypothesis": {"type": "string", "description": "What you expect to happen, and why."},
                "action": {
                    "type": "object",
                    "properties": {
                        "type": {"type": "string", "enum": actions},
                        "namespace": {"type": "string", "enum": namespaces,
                                      "description": "For every action but node_failure and load."},
                        "kind": {"type": "string",
                                 "description": "For every action but node_failure and load: group/Kind, for example apps/Deployment."},
                        "name": {"type": "string", "description": "For every action but node_failure and load: the workload."},
                        "patch": {"type": "object", "description": "For type patch: the strategic merge patch."},
                        **({"fault": {"type": "string", "enum": list(FAULTS), "description": "For type fault."},
                            "params": {"type": "object", "description": "For type fault: the fault's parameters."},
                            "to": {"type": "string", "description": "For a network fault: the workload whose traffic it limits it to."}}
                           if faults else {}),
                        **({"node": {"type": "string", "description": "For node_failure: one node, from Placement."},
                            "zone": {"type": "string", "description": "For node_failure: every worker node of a zone."},
                            "mode": {"type": "string", "enum": modes, "description": "For node_failure."}}
                           if node_actions != "none" else {}),
                    },
                    "required": ["type"],
                },
                "second_change": {"type": "object", "description": f"Optional: a second change ({combinable}), "
                                                       "with the same fields as action, made right after it and restored with it."},
                "journeys": {"type": "array", "items": {"type": "string", "enum": journey_names},
                             "description": "The journeys to measure, from the profile."},
                "restore_after_s": {"type": "integer",
                                    "description": "For patch and node_failure: seconds the change stays in place before it is restored."},
                **({"users_per_second": {"type": "integer", "description": "Optional, for every type but load: new users a second per journey, instead of the normal rate."}}
                   if top else {}),
            },
            "required": ["hypothesis", "action", "journeys"],
        },
    }


def check(args, roe, target, done):
    """Every rule an experiment must pass before anything is touched. Returns an error, or None."""
    action = args.get("action") or {}
    names = args.get("journeys") or []
    profile = {j["name"]: j for j in target["journeys"]}
    if not str(args.get("hypothesis", "")).strip():
        return "hypothesis must not be empty"
    if done >= roe["max_experiments"]:
        return f"the run already ran its {roe['max_experiments']} experiments"
    if action.get("type") not in ACTIONS:
        return f"action.type must be one of {ACTIONS}"
    second = args.get("second_change")
    normal, top = target["measurement"]["new_users_per_second"], roe["max_load_users_per_second"]
    rate = args.get("users_per_second")
    if action["type"] == "load":
        if second or rate is not None:
            return "a load experiment sets its own rates and takes no second_change and no users_per_second"
        if not top:
            return "load is not allowed by the Rules of Engagement"
        if not load_allowed(roe, target):
            return (f"load needs load.expected_peak_users_per_second in target.yaml, at least the normal rate "
                    f"({normal}), and max_load_users_per_second ({top}) above it")
        if not load_journeys(roe, target):
            return "every journey writes data, which the Rules of Engagement do not allow"
        return None
    if rate is not None and (not config.positive_int(rate) or not normal <= rate <= max(normal, top)):
        return f"users_per_second must be {normal} to {max(normal, top)}"
    if action["type"] == "node_failure":
        # Which nodes, and whether protected workloads run on them, is checked against the placement
        # in run_experiment, just before anything is touched.
        error = node_failure.check(action, roe)
        if error:
            return error
        if second:
            return "a node failure cannot be combined with a second change (second_change)"
    else:
        error = check_change(action, roe)
        if error:
            return error
    if second is not None:
        if not isinstance(second, dict) or second.get("type") not in COMBINABLE:
            return f"second_change must be a change of type {', '.join(COMBINABLE)}"
        error = check_change(second, roe)
        if error:
            return f"second_change: {error}"
    if not names or any(name not in profile for name in names):
        return f"journeys must be names from the profile: {sorted(profile)}"
    if not roe["allow_write_journeys"] and any(profile[name].get("writes") for name in names):
        return "journeys that write data are not allowed by the Rules of Engagement"
    if {action["type"], (second or {}).get("type")} & {"patch", "fault", "node_failure"}:
        restore_after = args.get("restore_after_s")
        if not config.positive_int(restore_after) or restore_after > roe["max_restore_after_s"]:
            return f"restore_after_s must be 1 to {roe['max_restore_after_s']}"
    return None


def load_journeys(roe, target):
    """The journeys a load experiment runs: all of them, except those that write data when the RoE forbids it."""
    return [j["name"] for j in target["journeys"] if roe["allow_write_journeys"] or not j.get("writes")]


def check_change(action, roe):
    """The rules of one change to a workload (patch, delete_pod or fault). Returns an error, or None."""
    if action.get("namespace") not in roe["scope"]["namespaces"]:
        return f"namespace '{action.get('namespace')}' is out of scope"
    kind = str(action.get("kind", ""))
    if "/" not in kind or not action.get("name"):
        return "action needs kind as group/Kind and a name"
    if config.denied(kind, roe["deny"]):
        return f"kind '{kind}' is denied by the Rules of Engagement"
    for name in (action["name"], action.get("to")):
        if name in roe["protected_workloads"]:
            return f"'{name}' is protected by the Rules of Engagement: measure it, never change it"
    if action["type"] == "patch" and (not isinstance(action.get("patch"), dict) or not action["patch"]):
        return "a patch action needs a non-empty patch"
    if action["type"] == "fault":
        if not roe["faults"]:
            return "faults are not allowed by the Rules of Engagement"
        if action.get("fault") not in FAULTS:
            return f"a fault needs fault: one of {', '.join(FAULTS)}"
        if not isinstance(action.get("params", {}), dict):
            return "a fault's params must be an object"
        if action.get("to") is not None and (action["fault"] != "network" or not isinstance(action["to"], str)):
            return "to is the name of a workload, for a network fault only"
    return None


def missing_fault_tools(parts, server_tools):
    """The fault tools an experiment's changes need and this run did not load, sorted: the RoE may allow
    faults while the cluster does not (the chart values), and a fault in second_change is not in the
    schema's enum to stop it."""
    if not any(part.get("type") == "fault" for part in parts):
        return []
    return sorted(FAULT_TOOLS - set(server_tools))


def without_warmup(measurement, warmup):
    """A measurement without its warm-up seconds, renumbered from 0, with started_at moved to match."""
    return {"started_at": measurement["started_at"] + warmup,
            "measure_for_s": measurement["measure_for_s"] - warmup,
            "not_sent": measurement["not_sent"],
            "seconds": [{**s, "second": s["second"] - warmup}
                        for s in measurement["seconds"] if s["second"] >= warmup]}


async def wait_for_steady(measure, journeys, steady, settings):
    """Measure until every second of every journey is steady, up to steady_check_attempts times, waiting
    between tries so a system still recovering from the last experiment gets time. Returns the steady
    measurement without its warm-up (None if the system never got steady), the step of every try, and
    what went wrong in the last try."""
    warmup = settings["warmup_ignored_s"]
    steps = []
    problem = {}
    for attempt in range(settings["steady_check_attempts"]):
        if attempt:
            await asyncio.sleep(settings["wait_between_steady_checks_s"])
        measured = await measure(warmup + settings["steady_check_s"])
        steps.append(measured["step"])
        if measured["is_error"]:
            return None, steps, {"reason": f"steady check failed: {measured['content']}"}
        check = without_warmup(measured["content"], warmup)
        statuses = {j: judge.statuses_of(check, j, steady) for j in journeys}
        if all(status == "ok" for per_journey in statuses.values() for status in per_journey):
            return check, steps, {}
        problem = {"reason": f"not steady after {attempt + 1} steady checks",
                   "last_check": {j: judge.timeline(per_journey, set()) for j, per_journey in statuses.items()}}
    return None, steps, problem


async def make_change(conn, run_id, step_id, call, part, restore_after):
    """Make one change to a workload, its undo written first. Returns (what was done, error): the steps,
    the undo and its id for a change that is restored, or the error of a change that was not made."""
    target = {"namespace": part["namespace"], "kind": part["kind"], "name": part["name"]}
    what = f"{part['type']} {part['kind']} {part['name']}"
    if part["type"] == "delete_pod":
        deleted = await call(DELETE_POD, target)
        if deleted["is_error"]:
            return {"steps": [deleted["step"]]}, f"delete_pod failed: {deleted['content']}"
        return {"steps": [deleted["step"]], "what": what}, None
    if part["type"] == "patch":
        snap = await call(SNAPSHOT, target)
        if snap["is_error"]:
            return {"steps": [snap["step"]]}, f"snapshot failed: {snap['content']}"
        undo = {"tool": RESTORE, "args": {"snapshot_id": snap["content"]["snapshot_id"]}}
        undo_id = db.add_undo(conn, run_id, step_id, undo)
        changed = await call(PATCH, {**target, "patch": part["patch"],
                                     "resource_version": snap["content"]["resource_version"]})
        done = {"steps": [snap["step"], changed["step"]], "undo": undo, "undo_id": undo_id, "what": what}
        if changed["is_error"]:
            # Nothing changed: restoring only deletes the snapshot.
            await call(RESTORE, undo["args"])
            db.finish_undo(conn, undo_id, "done")
            return done, f"patch rejected: {changed['content']}"
        return done, None
    # A fault: its name is chosen here, so its undo is written before it exists.
    name = f"chaos-fault-{uuid.uuid4().hex[:12]}"
    undo = {"tool": DELETE_FAULT, "args": {"namespace": part["namespace"], "fault_kind": FAULTS[part["fault"]],
                                           "fault_name": name}}
    undo_id = db.add_undo(conn, run_id, step_id, undo)
    created = await call(CREATE_FAULT, {**target, "fault": part["fault"], "params": part.get("params") or {},
                                        "duration_s": restore_after, "fault_name": name,
                                        **({"to": part["to"]} if part.get("to") else {})})
    done = {"steps": [created["step"]], "undo": undo, "undo_id": undo_id, "what": what}
    if created["is_error"]:
        # Not created: deleting it finds nothing, which is done.
        await call(DELETE_FAULT, undo["args"])
        db.finish_undo(conn, undo_id, "done")
        return done, f"fault refused: {created['content']}"
    return done, None


def second_of(moment, measurement):
    """The second of the measurement in which a moment fell. k6 starts about a second after started_at,
    so one second is taken off: marking an action early is safe, marking it late would put its first
    broken second before it and turn the experiment inconclusive."""
    return max(1, int(moment - measurement["started_at"]) - 1)


async def run_experiment(conn, run_id, server_tools, roe, target, namespace, state, args):
    """Run one experiment from the model's plan. Recorded in steps as run_experiment, with every server call
    as its own step. Returns JSON text for the tool_result."""
    error = check(args, roe, target, state["experiments"])
    step_id, step = db.start_step(conn, run_id, RUN_EXPERIMENT_NAME, args, allowed=error is None)
    if error:
        db.finish_step(conn, step_id, {"error": error})
        return json.dumps({"step": step, "error": error,
                           "experiments_left": roe["max_experiments"] - state["experiments"]})

    scope = roe["scope"]["namespaces"]
    action = args["action"]
    names = load_journeys(roe, target) if action["type"] == "load" else args["journeys"]
    journeys = {j["name"]: j["steps"] for j in target["journeys"] if j["name"] in names}
    steady = target["steady_state"]
    entry = target["entrypoint"]
    settings = target["measurement"]
    # An experiment under load is measured at its own rate from the first steady check on, and its noise is
    # kept apart: how often a second is bad with nothing changed depends on the traffic.
    normal_rate = settings["new_users_per_second"]
    rate = args.get("users_per_second") or normal_rate
    noise_key = "noise" if rate == normal_rate else f"noise_at_{rate}"
    parts = [action] + ([args["second_change"]] if args.get("second_change") else [])
    restore_after = (args.get("restore_after_s", 0)
                     if {p["type"] for p in parts} & {"patch", "fault", "node_failure"} else 0)

    async def call(name, call_args):
        return json.loads(await tools_client.call_tool(conn, run_id, server_tools, scope, name, call_args))

    def measure(seconds, users_per_second=rate):
        return call(MEASURE, {"namespace": namespace, "service": entry["service"], "port": entry["port"],
                              "journeys": journeys, "measure_for_s": seconds,
                              "new_users_per_second": users_per_second,
                              "fail_request_after_s": settings["fail_request_after_s"]})

    def finish(result):
        """Record the result, and return it to the model with the experiment's own step to cite."""
        db.finish_step(conn, step_id, result)
        # How many experiments are left, so the model does not count refused calls as spent.
        return json.dumps({"step": step, **result,
                           "experiments_left": roe["max_experiments"] - state["experiments"]})

    async def placement_now():
        """The current placement of the whole scope, or (None, error)."""
        contents, placement_steps = {}, []
        for ns in scope:
            read = await call(node_failure.PLACEMENT, {"namespace": ns})
            if read["is_error"]:
                return None, f"placement failed: {read['content']}"
            contents[ns] = read["content"]
            placement_steps.append(read["step"])
        return node_failure.merge(contents), placement_steps

    # 0. Faults need their tools in this run. Nothing is touched or counted yet.
    missing = missing_fault_tools(parts, server_tools)
    if missing:
        return finish({"error": f"fault tools not loaded in this run: {missing}"})

    # For a node failure: which nodes, checked against where pods run right now. Nothing is counted yet.
    if action["type"] == "node_failure":
        missing = node_failure.NODE_TOOLS - server_tools
        if missing:
            return finish({"error": f"node tools not loaded in this run: {sorted(missing)}"})
        before, placement_steps = await placement_now()
        if before is None:
            return finish({"error": placement_steps})
        nodes, error = node_failure.targets(action, before, roe)
        if error:
            return finish({"error": error, "steps": {"placement": placement_steps}})

    # 1. Steady check: nothing is touched, and the experiment is not counted, until the system is steady.
    baseline, check_steps, problem = await wait_for_steady(measure, list(journeys), steady, settings)
    steps = {"steady_checks": check_steps}
    if baseline is None:
        return finish({"verdict": "not_run", "counted": False, **problem, "steps": steps})
    state["experiments"] += 1

    if action["type"] == "load":
        # What is normal for each journey: the run's noise so far, and the steady check just now.
        noise = judge.add_noise(state.get("noise", {}), {
            j: judge.counts_of(judge.statuses_of(baseline, j, steady)) for j in journeys})
        result = await load.run(measure, lambda m: without_warmup(m, settings["warmup_ignored_s"]), list(journeys),
                                target, roe["max_load_users_per_second"], noise)
        return finish({**result, "steps": {**steps, **result["steps"]}})

    # 2. Measure in the background, through the action, the time it stays and the recovery.
    # Its warm-up is thrown away before judging, as in the steady check: every run of k6 starts cold.
    warmup = settings["warmup_ignored_s"]
    before_action = settings["measure_before_action_s"]
    measuring = asyncio.create_task(
        measure(warmup + before_action + restore_after + settings["measure_after_restore_s"]))
    await asyncio.sleep(warmup + before_action)
    restore_time = None

    # 3. The action. Every undo is written before its change: a snapshot for a patch, the name of a fault.
    if action["type"] != "node_failure":
        applied = []
        steps["action"] = []

        async def undo(done):
            """Restore one change: put its snapshot back, or delete its fault."""
            restored = await call(done["undo"]["tool"], done["undo"]["args"])
            db.finish_undo(conn, done["undo_id"], "failed" if restored["is_error"] else "done")
            return restored

        for part in parts:
            done, error = await make_change(conn, run_id, step_id, call, part, restore_after)
            steps["action"] += done.get("steps", [])
            if error:
                # The change that failed was not made; the ones before it are undone.
                for earlier in reversed(applied):
                    await undo(earlier)
                measuring.cancel()
                return finish({"error": error, "steps": steps})
            applied.append(done)
            if len(applied) == 1:
                action_time = time.time()
        restorable = [done for done in applied if done.get("undo")]
        if restorable:
            await asyncio.sleep(restore_after)
            steps["restore"] = []
            for done in reversed(restorable):
                restored = await undo(done)
                steps["restore"].append(restored["step"])
                if restored["is_error"]:
                    measuring.cancel()
                    finish({"error": f"restore failed: {restored['content']}", "steps": steps})
                    raise RuntimeError(f"restore failed for {done['what']}; undo {done['undo_id']} is still pending")
            restore_time = time.time()
    else:
        undos = {}

        async def roll_back(reason, failed_step):
            """Undo every node already touched, after a node action failed half way."""
            for node, undo_id in undos.items():
                restored = await call(node_failure.RESTORE_NODE, undo_args[node])
                db.finish_undo(conn, undo_id, "failed" if restored["is_error"] else "done")
            measuring.cancel()
            return finish({"error": reason, "steps": {**steps, "failed": failed_step}})

        # Every undo is written before its node is touched, so a crash leaves a record of it.
        undo_args = {node: {"node": node, "was_unschedulable": not before["nodes"][node]["schedulable"]}
                     for node in nodes}
        steps["action"] = []
        for node in nodes:
            undos[node] = db.add_undo(conn, run_id, step_id, {"tool": node_failure.RESTORE_NODE,
                                                             "args": undo_args[node]})
            cordoned = await call(node_failure.CORDON, {"node": node})
            steps["action"].append(cordoned["step"])
            if cordoned["is_error"]:
                return await roll_back(f"cordon {node} failed: {cordoned['content']}", cordoned["step"])
        evictions = {}
        for node in nodes:
            if action["mode"] == "lost":
                acted = await call(node_failure.TAINT_LOST, {"node": node})
            else:
                drain_args = {"node": node}
                if roe["node_actions"] == "scope_only":
                    drain_args["namespaces"] = scope
                acted = await call(node_failure.EVICT, drain_args)
                if not acted["is_error"]:
                    evictions[node] = {key: acted["content"][key] for key in ("evicted", "blocked_by_pdb", "failed")}
            steps["action"].append(acted["step"])
            if acted["is_error"]:
                return await roll_back(f"{action['mode']} {node} failed: {acted['content']}", acted["step"])
        action_time = time.time()

        # Watch where pods go while the nodes are down, and keep only what changed.
        placement_events = []
        steps["placement"] = []

        async def watch_placement():
            last = before
            while not measuring.done():
                await asyncio.sleep(node_failure.POLL_S)
                now, read_steps = await placement_now()
                if now is None:
                    continue
                steps["placement"] += read_steps
                placement_events.extend(node_failure.changes(last, now, round(time.time() - action_time)))
                last = now

        watching = asyncio.create_task(watch_placement())
        await asyncio.sleep(restore_after)
        steps["restore"] = []
        for node in nodes:
            restored = await call(node_failure.RESTORE_NODE, undo_args[node])
            steps["restore"].append(restored["step"])
            if restored["is_error"]:
                db.finish_undo(conn, undos[node], "failed")
                watching.cancel()
                measuring.cancel()
                finish({"error": f"restore of {node} failed: {restored['content']}", "steps": steps})
                raise RuntimeError(f"restore failed for node {node}; undo {undos[node]} is still pending")
            db.finish_undo(conn, undos[node], "done")
        restore_time = time.time()

    # 4. Judge, once the measurement is complete.
    measured = await measuring
    if action["type"] == "node_failure":
        watching.cancel()
    steps["measurement"] = measured["step"]
    if measured["is_error"]:
        return finish({"verdict": "inconclusive", "reason": f"measurement failed: {measured['content']}",
                       "steps": steps})
    measurement = without_warmup(measured["content"], warmup)
    action_second = second_of(action_time, measurement)
    # The judge compares with the application's own noise, learned from the seconds before the action
    # of the run's experiments; an inconclusive one is left out, since its seconds were not normal.
    result = judge.judge(baseline, measurement, list(journeys), steady, action_second,
                              second_of(restore_time, measurement) if restore_time else None,
                              recover_from_restore=action["type"] != "node_failure",
                              noise=state.get(noise_key))
    if result["verdict"] != "inconclusive":
        state[noise_key] = judge.add_noise(state.get(noise_key, {}),
                                         judge.noise_seconds(measurement, list(journeys), steady, action_second))
    if rate != normal_rate:
        result["users_per_second"] = rate
    if action["type"] == "node_failure":
        result |= {"nodes": nodes, "mode": action["mode"], "placement_events": placement_events}
        if evictions:
            result["evictions"] = evictions
    return finish({**result, "steps": steps})
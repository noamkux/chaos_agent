"""The rules every experiment must pass before anything is touched, and the warm-up cut."""
import pytest

from experiments import runner


def experiment(**action):
    """A valid patch experiment, with action fields overridden."""
    return {"hypothesis": "web holds with one replica fewer",
            "action": {"type": "patch", "namespace": "shop", "kind": "apps/Deployment", "name": "web",
                       "patch": {"spec": {"replicas": 1}}, **action},
            "journeys": ["home"], "restore_after_s": 30}


def test_a_valid_patch_passes(roe, target):
    assert runner.check(experiment(), roe, target, done=0) is None


@pytest.mark.parametrize("change, message", [
    ({"hypothesis": " "}, "hypothesis"),
    ({"journeys": []}, "journeys must be names"),
    ({"journeys": ["nope"]}, "journeys must be names"),
    ({"restore_after_s": 0}, "restore_after_s must be 1 to 90"),
    ({"restore_after_s": 91}, "restore_after_s must be 1 to 90"),
    ({"restore_after_s": "30"}, "restore_after_s must be 1 to 90"),
])
def test_experiment_rules(roe, target, change, message):
    assert message in runner.check({**experiment(), **change}, roe, target, done=0)


@pytest.mark.parametrize("action, message", [
    ({"type": "rm -rf"}, "action.type"),
    ({"namespace": "kube-system"}, "out of scope"),
    ({"kind": "Deployment"}, "group/Kind"),
    ({"kind": "argoproj.io/Application"}, "denied"),
    ({"kind": "kustomize.toolkit.fluxcd.io/Kustomization"}, "denied"),
    ({"name": "db"}, "protected"),
    ({"patch": {}}, "non-empty patch"),
])
def test_action_rules(roe, target, action, message):
    assert message in runner.check(experiment(**action), roe, target, done=0)


def test_the_budget_is_enforced(roe, target):
    assert "already ran its 5" in runner.check(experiment(), roe, target, done=5)


def test_write_journeys_need_the_roe(roe, target):
    assert runner.check({**experiment(), "journeys": ["checkout"]}, roe, target, 0) is None
    no_writes = {**roe, "allow_write_journeys": False}
    assert "write data" in runner.check({**experiment(), "journeys": ["checkout"]}, no_writes, target, 0)


def test_a_deleted_pod_needs_no_restore_time(roe, target):
    args = {**experiment(type="delete_pod"), "restore_after_s": None}
    assert runner.check(args, roe, target, 0) is None


def test_node_failure_rules(roe, target):
    zone = {"hypothesis": "losing zone-a", "action": {"type": "node_failure", "zone": "zone-a", "mode": "drain"},
            "journeys": ["home"], "restore_after_s": 60}
    assert runner.check(zone, roe, target, 0) is None
    lost = {**zone, "action": {**zone["action"], "mode": "lost"}}
    assert "whole_node" in runner.check(lost, roe, target, 0)
    assert "not allowed" in runner.check(zone, {**roe, "node_actions": "none"}, target, 0)


def test_without_warmup():
    measurement = {"started_at": 100.0, "measure_for_s": 5, "not_sent": {"home": 0},
                   "seconds": [{"second": s, "journeys": {}} for s in range(5)]}
    cut = runner.without_warmup(measurement, 2)
    assert cut["measure_for_s"] == 3
    assert cut["started_at"] == 102.0
    assert [s["second"] for s in cut["seconds"]] == [0, 1, 2]


def test_the_schema_offers_node_failure_only_when_allowed():
    def offered(node_actions):
        action = runner.run_experiment_tool(["shop"], ["home"], node_actions)["input_schema"]["properties"]["action"]
        return action["properties"]["type"]["enum"], action["properties"].get("mode", {}).get("enum")
    assert offered("none") == (["patch", "delete_pod"], None)
    assert offered("scope_only") == (["patch", "delete_pod", "node_failure"], ["drain"])
    assert offered("whole_node")[1] == ["drain", "lost"]


def fault(**fields):
    """A valid fault experiment: web slow to api."""
    return {"hypothesis": "web holds with api 300 ms slower",
            "action": {"type": "fault", "namespace": "shop", "kind": "apps/Deployment", "name": "web",
                       "fault": "network", "params": {"action": "delay", "latency": "300ms"}, "to": "api", **fields},
            "journeys": ["home"], "restore_after_s": 30}


def test_a_fault_passes_and_needs_the_roe(roe, target):
    assert runner.check(fault(), roe, target, 0) is None
    assert "not allowed by the Rules" in runner.check(fault(), {**roe, "faults": False}, target, 0)


@pytest.mark.parametrize("fields, message", [
    ({"fault": "disk"}, "one of network"),
    ({"params": "fast"}, "params must be an object"),
    ({"to": "db"}, "protected"),
    ({"fault": "stress", "params": {"cpu_load": 50}}, "network fault only"),
])
def test_fault_rules(roe, target, fields, message):
    assert message in runner.check(fault(**fields), roe, target, 0)


def test_a_fault_needs_a_restore_time(roe, target):
    assert "restore_after_s" in runner.check({**fault(), "restore_after_s": None}, roe, target, 0)


def test_two_changes_together(roe, target):
    also = {"type": "delete_pod", "namespace": "shop", "kind": "apps/Deployment", "name": "web"}
    assert runner.check({**fault(), "second_change": also}, roe, target, 0) is None
    # A deleted pod alone needs no restore time; with a fault it does.
    combined = {**experiment(type="delete_pod"), "restore_after_s": None,
                "second_change": {"type": "fault", "namespace": "shop", "kind": "apps/Deployment", "name": "api",
                         "fault": "stress", "params": {"cpu_load": 80}}}
    assert "restore_after_s" in runner.check(combined, roe, target, 0)
    assert "second_change: " in runner.check({**fault(), "second_change": {**also, "name": "db"}}, roe, target, 0)
    assert "second_change must be" in runner.check({**fault(), "second_change": {"type": "node_failure", "zone": "zone-a"}}, roe, target, 0)
    zone = {"hypothesis": "losing zone-a", "action": {"type": "node_failure", "zone": "zone-a", "mode": "drain"},
            "journeys": ["home"], "restore_after_s": 60, "second_change": also}
    assert "cannot be combined" in runner.check(zone, roe, target, 0)


def test_the_schema_offers_faults_only_when_on():
    def actions(faults):
        schema = runner.run_experiment_tool(["shop"], ["home"], "none", faults)
        return schema["input_schema"]["properties"]["action"]["properties"]["type"]["enum"], schema["description"]
    assert actions(False)[0] == ["patch", "delete_pod"] and "Chaos Mesh" not in actions(False)[1]
    assert actions(True)[0] == ["patch", "delete_pod", "fault"] and "Chaos Mesh" in actions(True)[1]
    assert "second_change: a second change, of type patch or delete_pod," in actions(False)[1]
    assert "of type patch, delete_pod or fault," in actions(True)[1]


def test_a_fault_needs_its_tools_in_the_run_even_as_a_second_change():
    tools = runner.EXPERIMENT_TOOLS
    second = {"type": "fault", "fault": "stress"}
    assert runner.missing_fault_tools([experiment()["action"]], tools) == []
    assert runner.missing_fault_tools([experiment()["action"], second], tools) == sorted(runner.FAULT_TOOLS)
    assert runner.missing_fault_tools([experiment()["action"], second], tools | runner.FAULT_TOOLS) == []


class Calls:
    """The server tools as make_change calls them, and the undo log, without a server or a database."""
    def __init__(self, fail=()):
        self.made, self.undos, self.fail = [], {}, set(fail)

    async def __call__(self, name, args):
        self.made.append((name, args))
        error = name in self.fail
        content = {"snapshot_id": "s1", "resource_version": "7"} if name == runner.SNAPSHOT else "refused" if error else {}
        return {"step": len(self.made), "is_error": error, "content": content}


@pytest.fixture
def undo_log(monkeypatch):
    log = {}
    monkeypatch.setattr(runner.db, "add_undo", lambda conn, run_id, step_id, undo: log.setdefault(len(log) + 1, [undo, "pending"]) and len(log))
    monkeypatch.setattr(runner.db, "finish_undo", lambda conn, undo_id, status: log[undo_id].__setitem__(1, status))
    return log


def test_a_fault_has_its_undo_written_before_it_is_created(undo_log):
    import asyncio
    calls = Calls()
    done, error = asyncio.run(runner.make_change(None, 1, 1, calls, fault()["action"], 30))
    assert error is None and calls.made[0][0] == runner.CREATE_FAULT
    name = calls.made[0][1]["fault_name"]
    assert undo_log[1] == [{"tool": runner.DELETE_FAULT, "args": {"namespace": "shop", "fault_kind": "chaos-mesh.org/NetworkChaos",
                                                                    "fault_name": name}}, "pending"]
    assert calls.made[0][1]["duration_s"] == 30 and calls.made[0][1]["to"] == "api"


def test_a_refused_fault_or_patch_leaves_no_undo_pending(undo_log):
    import asyncio
    _, error = asyncio.run(runner.make_change(None, 1, 1, Calls(fail={runner.CREATE_FAULT}), fault()["action"], 30))
    assert "fault refused" in error and undo_log[1][1] == "done"
    _, error = asyncio.run(runner.make_change(None, 1, 1, Calls(fail={runner.PATCH}), experiment()["action"], 30))
    assert "patch rejected" in error and undo_log[2][1] == "done"


def test_a_refused_experiment_says_how_many_are_left(roe, target, monkeypatch):
    import asyncio
    import json
    monkeypatch.setattr(runner.db, "start_step", lambda conn, run_id, name, args, allowed: (1, 11))
    monkeypatch.setattr(runner.db, "finish_step", lambda conn, step_id, result: None)
    bad = {**fault(), "action": {**fault()["action"], "namespace": None}}
    result = json.loads(asyncio.run(runner.run_experiment(None, 1, set(), roe, target, "shop", {"experiments": 4}, bad)))
    assert "out of scope" in result["error"] and result["step"] == 11
    assert result["experiments_left"] == roe["max_experiments"] - 4


def test_the_schema_asks_for_the_workload_of_a_fault_too():
    action = runner.run_experiment_tool(["shop"], ["home"], "none", True)["input_schema"]["properties"]["action"]
    assert all("but node_failure" in action["properties"][field]["description"] for field in ("namespace", "kind", "name"))


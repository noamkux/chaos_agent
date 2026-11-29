"""The random plan of eval/baseline.py: the space it draws from and how a seed draws it."""
import baseline

WORKLOADS = [{"kind": "apps/Deployment", "name": "api"}, {"kind": "apps/StatefulSet", "name": "queue"}]


def test_the_space_is_every_change_to_every_workload_and_every_zone_lost():
    space = baseline.random_space("shop", WORKLOADS, ["zone-a", "zone-b"], ["home"], faults=True)
    per_workload = 2 + len(baseline.RANDOM_FAULTS)
    assert len(space) == 2 * per_workload + 2
    queue = [e["action"] for e in space if e["action"].get("name") == "queue"]
    assert {a["type"] for a in queue} == {"delete_pod", "patch", "fault"}
    assert all(a["kind"] == "apps/StatefulSet" and a["namespace"] == "shop" for a in queue)
    # A script does not guess the dependencies: no fault is limited to another workload.
    assert not any("to" in e["action"] for e in space)
    assert all(e["journeys"] == ["home"] for e in space)
    assert all(e["restore_after_s"] for e in space if e["action"]["type"] != "delete_pod")


def test_without_faults_the_space_has_no_fault():
    space = baseline.random_space("shop", WORKLOADS, ["zone-a"], ["home"], faults=False)
    assert len(space) == 5 and not any(e["action"]["type"] == "fault" for e in space)


def test_a_seed_always_draws_the_same_experiments_without_repeats():
    space = baseline.random_space("shop", WORKLOADS, ["zone-a", "zone-b"], ["home"], faults=True)
    first = baseline.random_plan(space, 1, 15)
    assert first == baseline.random_plan(space, 1, 15)
    assert first != baseline.random_plan(space, 2, 15)
    assert len(first) == 15 and len({repr(e) for e in first}) == 15
    assert len(baseline.random_plan(space, 1, 100)) == len(space)

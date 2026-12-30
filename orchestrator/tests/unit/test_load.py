"""The load experiment with a fake application that breaks above a given rate: the rates, when it stops, the
verdict against the expected peak, and what the runner allows."""
import asyncio
import json

import pytest

from experiments import load, runner


@pytest.fixture
def busy(target):
    """A target that expects a peak of 8 new users a second."""
    return {**target, "load": {"expected_peak_users_per_second": 8, "step_s": 20}}


@pytest.fixture
def allowed(roe):
    return {**roe, "max_load_users_per_second": 20}


def application(breaks_above, not_sent_above=None, refused_above=None, stays_broken=False):
    """A fake measure(seconds, rate), and the rates it was asked for."""
    asked = []

    async def measure(seconds, rate):
        overloaded = rate > breaks_above or (stays_broken and any(r > breaks_above for r in asked))
        asked.append(rate)
        if refused_above and rate > refused_above:
            return {"step": len(asked), "is_error": True, "content": "new_users_per_second must be 1 to 10"}
        second = ({"ok": 0, "failed": rate, "p95_ms": 9000, "errors": {"timeout": rate}} if overloaded
                  else {"ok": rate, "failed": 0, "p95_ms": 50, "errors": {}})
        left_out = 7 if not_sent_above and rate > not_sent_above else 0
        return {"step": len(asked), "is_error": False, "content": {
            "started_at": 0.0, "measure_for_s": seconds, "not_sent": {"home": left_out, "checkout": 0},
            "seconds": [{"second": s, "journeys": {"home": second, "checkout": second}} for s in range(seconds)]}}

    return measure, asked


def run(target, measure, top=20):
    return asyncio.run(load.run(measure, lambda m: runner.without_warmup(m, 5), ["home", "checkout"], target, top, {}))


@pytest.mark.parametrize("normal, peak, top, expected", [
    (2, 8, 20, [4, 8, 16, 20]), (2, 10, 20, [4, 8, 10, 16, 20]), (2, 50, 10, [4, 8, 10]), (1, 1, 3, [2, 3])])
def test_rates_double_and_always_include_the_peak(normal, peak, top, expected):
    assert load.rates(normal, peak, top) == expected


def test_breaking_below_the_peak_is_broke_and_stops_there(busy):
    measure, asked = application(breaks_above=5)
    result = run(busy, measure)
    assert (result["verdict"], result["held_users_per_second"], result["broke_at_users_per_second"]) == ("broke", 4, 8)
    # It never goes higher, and measures the normal rate afterwards.
    assert asked == [4, 8, 2]
    assert result["journeys"]["home"]["recovered_after_s"] == 0
    assert result["journeys"]["home"]["timeline"].split("|") == ["." * 20, "x" * 20, "." * 30]


def test_breaking_above_the_peak_is_its_limit_not_a_weakness(busy):
    measure, _ = application(breaks_above=10)
    result = run(busy, measure)
    assert (result["verdict"], result["broke_at_users_per_second"]) == ("withstood", 16)


def test_holding_every_rate(busy):
    measure, asked = application(breaks_above=100)
    result = run(busy, measure)
    assert (result["verdict"], result["held_users_per_second"], result["broke_at_users_per_second"]) == ("withstood", 20, None)
    assert asked == [4, 8, 16, 20]


def test_a_system_that_stays_broken_did_not_recover(busy):
    measure, _ = application(breaks_above=5, stays_broken=True)
    assert run(busy, measure)["journeys"]["home"]["recovered_after_s"] is None


@pytest.mark.parametrize("limits, message", [({"not_sent_above": 4}, "could not send 7 users"),
                                             ({"refused_above": 4}, "must be 1 to 10")])
def test_the_load_runner_running_out_is_not_the_application_breaking(busy, limits, message):
    measure, _ = application(breaks_above=100, **limits)
    result = run(busy, measure)
    assert (result["verdict"], result["held_users_per_second"]) == ("inconclusive", 4)
    assert message in result["reason"]


def test_a_top_below_the_peak_is_inconclusive(busy):
    measure, _ = application(breaks_above=100)
    result = run(busy, measure, top=6)
    assert result["verdict"] == "inconclusive" and "allow no more" in result["reason"]


LOAD = {"hypothesis": "the shop holds its busiest hour", "action": {"type": "load"}, "journeys": ["home"]}
PATCH = {"hypothesis": "web holds with one replica fewer", "journeys": ["home"], "restore_after_s": 30,
         "action": {"type": "patch", "namespace": "shop", "kind": "apps/Deployment", "name": "web",
                    "patch": {"spec": {"replicas": 1}}}}


def test_load_needs_the_roe_and_a_peak(roe, allowed, target, busy):
    assert runner.check(LOAD, allowed, busy, 0) is None
    assert "not allowed by the Rules" in runner.check(LOAD, roe, busy, 0)
    assert "expected_peak" in runner.check(LOAD, allowed, target, 0)
    assert "already ran" in runner.check(LOAD, allowed, busy, 5)
    assert "sets its own rates" in runner.check({**LOAD, "users_per_second": 5}, allowed, busy, 0)


def test_other_experiments_run_under_load_only_within_the_roe(roe, allowed, target):
    assert runner.check({**PATCH, "users_per_second": 8}, allowed, target, 0) is None
    assert "2 to 20" in runner.check({**PATCH, "users_per_second": 21}, allowed, target, 0)
    assert "2 to 2" in runner.check({**PATCH, "users_per_second": 8}, roe, target, 0)


def test_load_leaves_out_journeys_that_write_when_the_roe_does(allowed, target):
    assert runner.load_journeys(allowed, target) == ["home", "checkout"]
    assert runner.load_journeys({**allowed, "allow_write_journeys": False}, target) == ["home"]


def test_the_schema_offers_load_only_when_allowed():
    def offered(**given):
        schema = runner.run_experiment_tool(["shop"], ["home"], **given)["input_schema"]["properties"]
        return "load" in schema["action"]["properties"]["type"]["enum"], "users_per_second" in schema
    assert offered() == (False, False)
    assert offered(top=20) == (False, True)
    assert offered(top=20, peak=8) == (True, True)


@pytest.mark.parametrize("args, sent", [(LOAD, [2, 4, 8, 2]), ({**PATCH, "users_per_second": 4}, [4, 4])])
def test_the_runner_measures_at_the_right_rates(allowed, busy, monkeypatch, args, sent):
    """Through run_experiment itself: the steady check first, then the experiment, with the servers faked."""
    measure, _ = application(breaks_above=5)
    rates, tools, state = [], [], {"experiments": 0}

    async def call_tool(conn, run_id, allowed_tools, scope, name, call_args):
        tools.append(name)
        if name == runner.MEASURE:
            rates.append(call_args["new_users_per_second"])
            assert args["action"]["type"] != "load" or set(call_args["journeys"]) == {"home", "checkout"}
            return json.dumps(await measure(call_args["measure_for_s"], call_args["new_users_per_second"]))
        return json.dumps({"step": 1, "is_error": False, "content": {"snapshot_id": "s", "resource_version": "1"}})

    async def no_wait(seconds):
        return None

    monkeypatch.setattr(runner.tools_client, "call_tool", call_tool)
    monkeypatch.setattr(runner.asyncio, "sleep", no_wait)
    for name, value in {"start_step": (1, 9), "finish_step": None, "add_undo": 1, "finish_undo": None}.items():
        monkeypatch.setattr(runner.db, name, lambda *a, value=value, **k: value)
    result = json.loads(asyncio.run(runner.run_experiment(None, 1, runner.EXPERIMENT_TOOLS, allowed, busy, "shop", state, args)))
    assert rates == sent, result
    assert state["experiments"] == 1
    if args is LOAD:
        assert result["verdict"] == "broke" and set(tools) == {runner.MEASURE}
        assert result["steps"]["steady_checks"] and result["steps"]["measurements"]
    else:
        assert result["users_per_second"] == 4 and "noise" not in state

"""The load experiment: raise the number of users in steps until something breaks (ADR-0043). Nothing in the
cluster is changed; load-runner only sends more traffic.

Terms used in this file:
- rate: new users a second, for each journey. Every journey gets the same rate at once, as at a busy hour.
- normal: the rate of every other measurement (measurement.new_users_per_second in target.yaml).
- peak: the busiest rate the application team expects (load.expected_peak_users_per_second).
- top: the highest rate the Rules of Engagement allow (max_load_users_per_second).

Flow: rates() plans the steps. run() measures them one by one, judges each with the judge's own rule, stops
at the first one that breaks, then measures the normal rate again, to see whether the system comes back.
"""
from experiments import judge


def rates(normal, peak, top):
    """The rates to try, rising: doubled from the normal one up to the top, and the expected peak itself,
    so the verdict never depends on a rate that was not measured."""
    steps, rate = {top}, normal * 2
    while rate < top:
        steps.add(rate)
        rate *= 2
    if normal < peak <= top:
        steps.add(peak)
    return sorted(steps)


def verdict_of(held, broke_at, peak, stopped):
    """broke when it broke at or below the expected peak, withstood when it held the expected peak, even if a
    higher rate broke it, inconclusive when the peak was never reached. Returns (verdict, reason or None)."""
    if broke_at is not None and broke_at <= peak:
        return "broke", None
    if held >= peak:
        return "withstood", None
    return "inconclusive", (f"held {held} new users a second per journey, and the expected peak of {peak} was not "
                            f"measured: {stopped or 'the Rules of Engagement allow no more'}")


async def run(measure, cut_warmup, journeys, target, top, noise):
    """Raise the load until a journey is worse than its own noise, or the top rate held. measure(seconds, rate)
    runs one measurement; cut_warmup removes its first seconds. Returns the experiment's result."""
    steady, settings, load = target["steady_state"], target["measurement"], target["load"]
    normal, peak = settings["new_users_per_second"], load["expected_peak_users_per_second"]
    held, broke_at, stopped = normal, None, None
    timelines = {journey: [] for journey in journeys}
    last, broken, tested, steps = None, [], [], []
    for rate in rates(normal, peak, top):
        measured = await measure(settings["warmup_ignored_s"] + load["step_s"], rate)
        steps.append(measured["step"])
        if measured["is_error"]:
            stopped = f"the measurement at {rate} failed: {measured['content']}"
            break
        last = cut_warmup(measured["content"])
        statuses = {journey: judge.statuses_of(last, journey, steady) for journey in journeys}
        for journey in journeys:
            timelines[journey].append(judge.timeline(statuses[journey], set()))
        broken = [journey for journey in journeys
                  if judge.degraded_against(statuses[journey], noise.get(journey, (0, 0, 0)))]
        not_sent = sum(last["not_sent"].values())
        tested.append({"users_per_second": rate, "broken": broken, **({"not_sent": not_sent} if not_sent else {})})
        if broken:
            broke_at = rate
            break
        if not_sent:
            # Every user that was sent got a good answer: k6 ran out of users, the application did not break.
            stopped = (f"at {rate}, load-runner could not send {not_sent} users: raise "
                       "servers.levels.probe.limits.maxConcurrentUsersPerJourney in the chart values")
            break
        held = rate

    recovery = None
    if broke_at is not None:
        # Back to the normal rate at once: a system that stays broken after the load is gone is a finding of its own.
        after = await measure(settings["measure_after_restore_s"], normal)
        steps.append(after["step"])
        recovery = None if after["is_error"] else after["content"]

    verdict, reason = verdict_of(held, broke_at, peak, stopped)
    results = {}
    for journey in journeys if last else []:
        bad = judge.statuses_of(last, journey, steady)
        results[journey] = {"after_action": judge.phase(last, journey, 0, last["measure_for_s"]),
                            "broken_s": sum(status != "ok" for status in bad),
                            "longest_broken_s": judge.longest_bad_run(bad),
                            "not_sent": last["not_sent"].get(journey, 0)}
        if recovery:
            statuses = judge.statuses_of(recovery, journey, steady)
            timelines[journey].append(judge.timeline(statuses, set()))
            results[journey]["recovered_after_s"] = judge.recovered_at(statuses, 0)
        results[journey]["timeline"] = "|".join(timelines[journey])
    return {"verdict": verdict, **({"reason": reason} if reason else {}),
            "held_users_per_second": held, "broke_at_users_per_second": broke_at,
            "expected_peak_users_per_second": peak, "broken_journeys": broken, "rates": tested,
            **({"stopped": stopped} if stopped else {}), "journeys": results, "steps": {"measurements": steps}}

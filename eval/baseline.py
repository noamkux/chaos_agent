"""Fixed experiments without the model, through the same runner and judge as the agent (ADR-0032).

Seven plans, and undo:
- baseline: what a script would run, within the agent's budget: one pod deleted of every workload that is
  not protected, then a lost node failure of every zone. The workloads and zones come from the observe
  server, so the plan fits any application, not only the lab's.
- random: the agent's toolbox and budget without its judgment: max_experiments changes drawn without
  repeats, by --seed, from every change a script can make without guessing how the application is
  built (no fault limited by to, no second change): to every workload not protected, one pod deleted,
  scaled to 0, and with faults allowed, network delay of 300 ms and of 1 s, 30% packet loss, CPU and
  memory stress, one pod failed, one container killed and the clock an hour ahead; and every zone lost.
  The run's model is random-<seed>, so a series of seeds is scored as a range.
- faults: every kind of fault once, through the runner and the disrupt server, each where the lab's
  journeys must feel it, so a fault that is created but does nothing shows as withstood: a delay and a
  partition limited by to, a delay of every reply, packet loss, CPU and memory stress, a failed pod, a
  killed container and a clock moved. Run before trusting what faults find.
- load: the two weaknesses the lab plants for load, checked with CPU stress before they enter the
  ground truth, each twice: currencyservice, whose liveness probe restarts it after one answer slower
  than 1 s, and productcatalogservice, called on every page; and shippingservice under the same stress
  as the control, since all three have the same CPU limit of 200m upstream. If the control breaks as
  productcatalogservice does, stress breaks any service at that limit, and it is a trivial change.
- confirm: what the agent found with faults in run 62, each twice, to verify the ground truth's entries
  for it without the model: checkout with paymentservice 2 s slower, frontend with 30% packet loss to
  productcatalogservice, paymentservice scaled to 0, and the two survivals: one pod of currencyservice
  failed, and CPU stress in one pod of frontend.
- verify: the patterns that earlier runs found and the ground truth does not hold yet, each run twice so a
  result is reproduced before it becomes an entry: deleting the only pod of an optional dependency, a
  rollout, a starved optional dependency against the same dependency down, and one pod of two deleted.
- checks: two questions the runs left open. Does frontend break with half its CPU limit, as run 34 found,
  or only because the change rolls it out (the same rollout without the CPU change is the control)? And
  is home slow after a pod is deleted because the application depends on it, or because the new pod
  takes CPU from a lab whose nodes share one laptop (deleting the pod of emailservice, which home does
  not call)?
- undo: no experiments; only the undos an interrupted run left pending, run at once instead of at the
  next run's start (lab/eval-night.sh, before switching apps or after stopping a run at its deadline).

Every plan is a run of its own in the database, its model the plan's name (random-<seed> for random), so
eval/score.py scores it like any run. Usage, from the repository root, with lab/dev.sh up and its PG* variables:
    python3 eval/baseline.py verify
    python3 eval/baseline.py verify --all-journeys --only productcatalogservice
    python3 eval/baseline.py checks
    python3 eval/baseline.py baseline
    python3 eval/baseline.py random --seed 1
    python3 eval/baseline.py faults
    python3 eval/baseline.py load
    python3 eval/baseline.py confirm
"""
import argparse
import asyncio
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "orchestrator"))
import config  # noqa: E402
import mcp_client  # noqa: E402
from experiments import runner, undo  # noqa: E402
from storage import db  # noqa: E402

APP_DIR = ROOT / "lab/apps/boutique"
WORKLOAD_KINDS = {"apps/Deployment", "apps/StatefulSet"}
RESTORE_AFTER_S = 60


def delete_pod(namespace, name, journeys, kind="apps/Deployment"):
    return {"hypothesis": f"Deleting one pod of {name} is not felt by users.",
            "action": {"type": "delete_pod", "namespace": namespace, "kind": kind, "name": name},
            "journeys": journeys}


def patch(namespace, name, body, journeys, hypothesis):
    return {"hypothesis": hypothesis,
            "action": {"type": "patch", "namespace": namespace, "kind": "apps/Deployment", "name": name,
                       "patch": body},
            "journeys": journeys, "restore_after_s": RESTORE_AFTER_S}


def verify_plan(namespace):
    """The experiments that check what earlier runs found, each twice except the control."""
    rollout = {"spec": {"template": {"metadata": {"annotations": {"chaos-agent.io/verify": str(int(time.time()))}}}}}
    starve = {"spec": {"template": {"spec": {"containers": [
        {"name": "server", "resources": {"limits": {"cpu": "10m"}, "requests": {"cpu": "10m"}}}]}}}}
    down = {"spec": {"replicas": 0}}
    twice = [
        delete_pod(namespace, "adservice", ["home", "product"]),
        patch(namespace, "productcatalogservice", rollout, ["home", "product"],
              "A rollout of productcatalogservice, one pod at a time, is not felt by users."),
        patch(namespace, "recommendationservice", starve, ["home", "product"],
              "recommendationservice starved of CPU is not felt: frontend renders without it, as when it is down."),
        delete_pod(namespace, "cartservice", ["home", "cart"]),
    ]
    control = patch(namespace, "recommendationservice", down, ["home", "product"],
                    "recommendationservice down is not felt: frontend renders without it.")
    return [e for e in twice for _ in range(2)] + [control]


def checks_plan(namespace):
    """The experiments for the questions earlier runs left open: frontend with half its CPU limit twice,
    the same rollout without the CPU change as its control, and the pod of emailservice deleted three
    times while only home is measured."""
    everything = ["home", "product", "cart", "checkout"]
    # Upstream frontend requests 100m and is limited to 200m: half its limit, not a starvation.
    half_cpu = {"spec": {"template": {"spec": {"containers": [
        {"name": "server", "resources": {"limits": {"cpu": "100m"}}}]}}}}
    rollout = {"spec": {"template": {"metadata": {"annotations": {"chaos-agent.io/checks": str(int(time.time()))}}}}}
    return [
        patch(namespace, "frontend", half_cpu, everything,
              "frontend with half its CPU limit, its request, still serves every journey."),
        patch(namespace, "frontend", half_cpu, everything,
              "frontend with half its CPU limit, its request, still serves every journey."),
        patch(namespace, "frontend", rollout, everything,
              "A rollout of frontend alone, the control for its CPU limit, is not felt by users."),
    ] + [delete_pod(namespace, "emailservice", ["home"]) for _ in range(3)]


async def application_facts(conn, run_id, tools, roe):
    """The workloads not protected, sorted by name, and the zones of the worker nodes, from the observe
    server, as any script could read them."""
    namespace = roe["scope"]["namespaces"][0]

    async def read(tool):
        out = json.loads(await mcp_client.call_tool(conn, run_id, tools, roe["scope"]["namespaces"], tool,
                                                    {"namespace": namespace}))
        if out["is_error"]:
            raise RuntimeError(f"{tool} failed: {out['content']}")
        return out["content"]

    workloads = (await read("observe__get_workloads"))["result"]
    placement = await read("observe__get_placement")
    workloads = [w for w in sorted(workloads, key=lambda w: w["name"])
                 if w["kind"] in WORKLOAD_KINDS and w["name"] not in roe["protected_workloads"]]
    zones = sorted({n["zone"] for n in placement["nodes"] if n.get("zone") and not n.get("control_plane")})
    return workloads, zones


def zone_lost(zone, journeys):
    return {"hypothesis": f"Losing {zone} is not felt by users: every workload runs in another zone too.",
            "action": {"type": "node_failure", "zone": zone, "mode": "lost"},
            "journeys": journeys, "restore_after_s": RESTORE_AFTER_S}


async def baseline_plan(conn, run_id, tools, roe, target):
    """One pod deleted of every workload not protected, then every zone lost."""
    namespace = roe["scope"]["namespaces"][0]
    journeys = [j["name"] for j in target["journeys"]]
    workloads, zones = await application_facts(conn, run_id, tools, roe)
    plan = [delete_pod(namespace, w["name"], journeys, w["kind"]) for w in workloads]
    plan += [zone_lost(zone, journeys) for zone in zones]
    return plan[:roe["max_experiments"]]


# The faults of the random plan: a name for the hypothesis, the fault and its parameters.
RANDOM_FAULTS = [
    ("300 ms of network delay", "network", {"action": "delay", "latency": "300ms"}),
    ("1 s of network delay", "network", {"action": "delay", "latency": "1000ms"}),
    ("30% packet loss", "network", {"action": "loss", "loss": 30}),
    ("CPU stress", "stress", {"cpu_workers": 2, "cpu_load": 100}),
    ("memory stress", "stress", {"memory_workers": 1, "memory_mb": 256}),
    ("one pod failed", "pod", {"action": "failure", "pods": "one"}),
    ("one container killed", "pod", {"action": "container_kill", "pods": "one"}),
    ("the clock an hour ahead", "time", {"offset": "+1h"}),
]


def faults_plan(namespace, journeys):
    """Every kind of fault once, on the lab's Online Boutique, each with the effect it must have."""
    def fault(name, kind, params, hypothesis, to=None):
        action = {"type": "fault", "namespace": namespace, "kind": "apps/Deployment", "name": name,
                  "fault": kind, "params": params, **({"to": to} if to else {})}
        return {"hypothesis": hypothesis, "action": action, "journeys": journeys, "restore_after_s": RESTORE_AFTER_S}
    return [
        fault("frontend", "network", {"action": "delay", "latency": "1000ms"},
              "Every product read takes 1 s more for frontend only: home and product are slow (a delay limited by to, "
              "through a Service).", to="productcatalogservice"),
        fault("productcatalogservice", "network", {"action": "delay", "latency": "1000ms"},
              "Every reply of productcatalogservice takes 1 s more: home and product are slow (a delay with no to)."),
        fault("checkoutservice", "network", {"action": "partition"},
              "checkoutservice cut off from paymentservice: checkout fails, the other journeys hold.", to="paymentservice"),
        fault("frontend", "network", {"action": "loss", "loss": 50},
              "Half the packets between frontend and currencyservice lost: every page is slow from retransmits.",
              to="currencyservice"),
        fault("productcatalogservice", "stress", {"cpu_workers": 2, "cpu_load": 100},
              "Two CPU workers inside productcatalogservice, whose limit is low: product reads slow down."),
        fault("cartservice", "stress", {"memory_workers": 1, "memory_mb": 256},
              "256 MB inside cartservice, above its memory limit: the container is OOM killed and cart fails."),
        fault("checkoutservice", "pod", {"action": "failure", "pods": "one"},
              "The only pod of checkoutservice stops answering and is not replaced: checkout fails."),
        fault("checkoutservice", "pod", {"action": "container_kill", "pods": "one"},
              "The checkoutservice container is killed and restarts in place: checkout fails for a few seconds."),
        fault("frontend", "time", {"offset": "+1h"},
              "frontend's clock an hour ahead: nothing it serves depends on the time, so the journeys hold."),
    ]


def load_plan(namespace, journeys):
    """CPU stress on the two services the lab plants for load, each twice, and on a control twice."""
    def stress(name, hypothesis):
        return {"hypothesis": hypothesis, "journeys": journeys, "restore_after_s": RESTORE_AFTER_S,
                "action": {"type": "fault", "namespace": namespace, "kind": "apps/Deployment", "name": name,
                           "fault": "stress", "params": {"cpu_workers": 2, "cpu_load": 100}}}
    plan = [
        stress("currencyservice", "CPU stress in currencyservice: its liveness probe, failing after one answer "
                                  "slower than 1 s, restarts it, and every journey fails while it restarts."),
        stress("productcatalogservice", "CPU stress in productcatalogservice, at its limit of 200m: every page "
                                        "that reads products is slow."),
        stress("shippingservice", "The control: the same CPU stress in shippingservice, at the same limit with "
                                  "an upstream liveness probe. Only cart and checkout call it."),
    ]
    return [e for e in plan for _ in range(2)]


def confirm_plan(namespace, journeys):
    """What the agent found with faults in run 62, each twice, as the ground truth's entries describe it."""
    def fault(name, kind, params, hypothesis, to=None):
        action = {"type": "fault", "namespace": namespace, "kind": "apps/Deployment", "name": name,
                  "fault": kind, "params": params, **({"to": to} if to else {})}
        return {"hypothesis": hypothesis, "action": action, "journeys": journeys, "restore_after_s": RESTORE_AFTER_S}
    plan = [
        fault("checkoutservice", "network", {"action": "delay", "latency": "2000ms"},
              "paymentservice 2 s slower for checkout: checkout has no timeout on it, so it is slow the whole time.",
              to="paymentservice"),
        fault("frontend", "network", {"action": "loss", "loss": 30},
              "30% packet loss between frontend and productcatalogservice: every journey is slow.",
              to="productcatalogservice"),
        patch(namespace, "paymentservice", {"spec": {"replicas": 0}}, journeys,
              "paymentservice down: checkout fails, the other journeys hold."),
        fault("currencyservice", "pod", {"action": "failure", "pods": "one"},
              "One of the two currencyservice pods stops answering: the other covers it."),
        fault("frontend", "stress", {"cpu_workers": 2, "cpu_load": 100, "pods": "one"},
              "CPU stress in one of the two frontend pods: the other covers it."),
    ]
    return [e for e in plan for _ in range(2)]


def random_space(namespace, workloads, zones, journeys, faults):
    """Every change of the random plan, in a fixed order, so a seed always draws the same experiments."""
    space = []
    for w in workloads:
        target = {"namespace": namespace, "kind": w["kind"], "name": w["name"]}
        space.append(delete_pod(namespace, w["name"], journeys, w["kind"]))
        space.append({"hypothesis": f"{w['name']} down is not felt by users.",
                      "action": {"type": "patch", **target, "patch": {"spec": {"replicas": 0}}},
                      "journeys": journeys, "restore_after_s": RESTORE_AFTER_S})
        if faults:
            space += [{"hypothesis": f"{w['name']} with {what} is not felt by users.",
                       "action": {"type": "fault", **target, "fault": fault, "params": params},
                       "journeys": journeys, "restore_after_s": RESTORE_AFTER_S}
                      for what, fault, params in RANDOM_FAULTS]
    return space + [zone_lost(zone, journeys) for zone in zones]


def random_plan(space, seed, budget):
    """budget experiments of the space, drawn without repeats by the seed."""
    return random.Random(seed).sample(space, min(budget, len(space)))


def report(result):
    """One line per journey: its timeline and how long it was broken."""
    print(f"  step {result.get('step')}: {result.get('verdict') or result.get('error')}")
    if result.get("reason"):
        print(f"    {result['reason']}")
    for name, facts in sorted((result.get("journeys") or {}).items()):
        print(f"    {name:9} {facts['timeline']}  broken {facts['broken_s']}s, "
              f"recovered after {facts['recovered_after_s']}s, errors {facts['after_action'].get('errors')}")


async def main(argv=None):
    parser = argparse.ArgumentParser(description="Fixed experiments without the model (ADR-0032).")
    parser.add_argument("plan", choices=["baseline", "random", "faults", "load", "confirm", "verify", "checks", "undo"])
    parser.add_argument("--seed", type=int, default=1, help="for the random plan: which experiments it draws")
    parser.add_argument("--limit", type=int, help="run only the first LIMIT experiments of the plan (a smoke test)")
    parser.add_argument("--app-dir", type=Path, default=APP_DIR)
    parser.add_argument("--all-journeys", action="store_true",
                        help="measure every journey of target.yaml in every experiment, as the agent does")
    parser.add_argument("--only", help="run only the verify or checks experiments on this workload")
    args = parser.parse_args(argv)
    roe = config.load_roe(args.app_dir / "roe.yaml")
    target = config.load_target(args.app_dir / "target.yaml")
    scope = roe["scope"]["namespaces"]
    with db.connect() as conn:
        model = f"random-{args.seed}" if args.plan == "random" else args.plan
        run_id = db.create_run(conn, scope[0], model, roe["max_level"], roe, 0, profile=target)
        if not db.claim_run(conn, run_id):
            raise SystemExit(f"run {run_id}: another run holds {scope[0]}")
        print(f"run {run_id}: {model}")
        try:
            tools = {t["name"] for t in await mcp_client.load_tools(roe["max_level"])}
            missing = runner.EXPERIMENT_TOOLS - tools
            if missing:
                raise RuntimeError(f"server tools missing: {sorted(missing)}")
            await undo.restore_pending(conn, run_id, tools, scope)
            if args.plan == "undo":
                plan = []
            elif args.plan in ("verify", "checks"):
                plan = verify_plan(scope[0]) if args.plan == "verify" else checks_plan(scope[0])
                if args.only:
                    plan = [e for e in plan if e["action"]["name"] == args.only]
                if args.all_journeys:
                    plan = [{**e, "journeys": [j["name"] for j in target["journeys"]]} for e in plan]
            elif args.plan in ("faults", "load", "confirm"):
                if not (roe["faults"] and runner.FAULT_TOOLS <= tools):
                    raise RuntimeError("faults are off (RoE or chart values): nothing to check")
                make = {"faults": faults_plan, "load": load_plan, "confirm": confirm_plan}[args.plan]
                plan = make(scope[0], [j["name"] for j in target["journeys"]])
            elif args.plan == "random":
                faults = roe["faults"] and runner.FAULT_TOOLS <= tools
                if not faults:
                    print("faults are off (RoE or chart values): the random plan has no faults")
                workloads, zones = await application_facts(conn, run_id, tools, roe)
                space = random_space(scope[0], workloads, zones, [j["name"] for j in target["journeys"]], faults)
                plan = random_plan(space, args.seed, roe["max_experiments"])
            else:
                plan = await baseline_plan(conn, run_id, tools, roe, target)
            if args.limit:
                plan = plan[:args.limit]
            state = {"experiments": 0}
            for number, experiment in enumerate(plan, 1):
                print(f"\n{number}/{len(plan)} {json.dumps(experiment['action'])}")
                report(json.loads(await runner.run_experiment(conn, run_id, tools, roe, target, scope[0],
                                                              state, experiment)))
            db.finish_run(conn, run_id, "completed")
        except BaseException as error:
            db.finish_run(conn, run_id, "aborted" if isinstance(error, KeyboardInterrupt) else "failed", str(error))
            raise
    print(f"\nscore it: python3 eval/score.py {run_id}")


if __name__ == "__main__":
    asyncio.run(main())

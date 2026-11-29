# Eval

The question: does the agent find weaknesses a script would not, and at what cost (ADR-0011, ADR-0032)? The agent is scored against an answer key it never sees, beside a deterministic baseline, on a weak app and on a hardened one.

## How it is measured

- **The answer key** (`lab/apps/boutique/ground_truth.yaml`, `lab/apps/boutique-hardened/ground_truth.yaml`): one entry per action and workload, with the verdict it should get. Weaknesses should break, expected survivals should hold, and trivial changes (a CPU limit of 50m or less, a readiness probe on a missing path) break any service by design, so they are counted apart.
- **Found** means the agent's summary cites, as confirmed, an experiment that matches a weakness and broke. The baseline writes no summary, so it is compared on the experiments that broke.
- **The baseline** (`eval/baseline.py baseline`) runs without a model, through the same runner and judge: one pod deleted of every workload, then every zone lost.
- **The control group** (`lab/apps/boutique-hardened`): the same app with 3 replicas, zone spread, PDBs and preStop hooks.
- **`eval/score.py`** judges every stored experiment again from its timeline with the current judge, so any run in the database is scored by the current rules without running it again. Recall so far is what a series found together up to each run.
- **`lab/eval-night.sh`** runs every configuration on a laptop left alone, each series with its own memory starting from empty, and scores each series against its app's answer key.

## Results (the night of 2026-11-28, runs 39 to 59)

Weaknesses found and cited, summed over each series. "Before" is the answer key as written before the night; "after" adds what the night proved and the agent found (below).

| | Weak app, before (10) | Weak app, after (12) | Hardened, before (5) | Hardened, after (9) | Cost per run | Minutes per run |
|---|---|---|---|---|---|---|
| Baseline, no model (2 runs on the weak app, 1 on hardened) | 4 | 5 | 0 | 0 | $0 | 14 |
| Sonnet (5 runs weak, 4 hardened) | 5 | 6 | 3 | 6 | $0.24 | 21 to 28 |
| Opus (3 runs weak) | 5 | 7 | | | $0.87 | 25 to 38 |
| Haiku (3 runs weak) | 4 | 5 | | | $0.02 | 22 |

In all 23 steps: no undo left pending and no denied call. The full tables: [results.md](results.md).

## What the runs show

- **A rollout of productcatalogservice takes every journey down for about 25 s.** frontend's gRPC connection is one long HTTP/2 connection, balanced only when it opens, so every request goes to one pod; when a rollout replaces it, the connection stalls until frontend gives up. Nothing in the manifests shows it. Every Sonnet and Opus run on the weak app found it; Haiku never did; the baseline cannot, since it does not roll anything out. Without a model it broke 4 times out of 4.
- **It is not one service.** Opus rolled out cartservice six times and every time it broke, also with `minReadySeconds`; shippingservice and checkoutservice broke once each.
- **Losing zone-b abruptly stalls every journey for about 22 s,** even for services with two replicas, while a drain of the same node does not. The same pinned connections, to pods that died.
- **On the hardened app the baseline finds nothing and the agent finds 6 of 9.** Replicas, PDBs and zone spread cover what a script tries (a pod deleted, a zone lost), not what the agent tried: a required dependency down, and an optional one down, which times out every journey that calls it for about 21 s before frontend gives up on it.
- **Memory did not raise recall:** Sonnet found 5 of the 10 weaknesses in its first run and still 5 by its fifth (6 of 12 with the new entries): with memory it skips what is known, on purpose, and spends the run elsewhere.

## Is the agent justified?

Yes, as a way to discover weaknesses, not as a cheaper sweep.

- **Discovery:** the most important weakness, and every weakness the answer key did not hold, came from the agent. A script tests what someone already suspects; once the agent confirms a weakness, it can become a step of the baseline.
- **Depth:** the agent reproduces what it finds, reads what Kubernetes did (`inspect_workload`) to name the mechanism, and tries a fix.
- **Not coverage:** no run on the weak app scaled a required dependency to 0, so 5 of its weaknesses were never tested, which a script would find at once. 2 to 7 experiments a run were trivial.
- **The model:** Sonnet. Opus went furthest (7 of 12) for 3.6 times the cost; Haiku costs two cents a run but never found the rollout stall.

## What the eval itself found

- **A bug in the judge:** bad seconds were counted one by one against a fixed number, so scattered slow seconds on a loaded laptop added up to broke. The judge now learns each application's noise during the run (ADR-0036).
- **A wrong answer key:** an optional dependency down was an expected survival; on the hardened app it was 21 s of timeouts every time.
- **A finding that was not:** frontend at half its CPU limit broke once and held once, and the same rollout without the CPU change showed the same timeouts. It was the rollout.
- **The lab, not the app:** after a pod was deleted, home was slow for a few seconds on a loaded laptop. Deleting the pod of emailservice three times on a quiet one left home clean.

## Limitations

- One app, a few runs per configuration, on one laptop whose CPU the three nodes share.
- The new answer key entries came from the agent's own findings, which is why recall is given against the key as it was before the night too.
- On an app with almost no noise the judge is strict: two slow seconds in a row count as broke, the 1 or 2 false positives a run on the hardened app.
- Weaknesses that show only under load are not scored, since no action raises the load yet.
- Opus and Haiku were not run on the hardened app.

## Running it

```bash
lab/eval-night.sh check                      # everything the night needs, changes nothing
lab/eval-night.sh run                        # the night, until DEADLINE (08:00)
lab/eval-night.sh score ~/chaos-night/<stamp>   # score a night again after the answer key changed
python3 eval/baseline.py baseline            # one baseline run (lab/dev.sh up first)
.venv/bin/python eval/score.py <runs> [--ground-truth <file>]
```

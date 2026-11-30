# Eval

The question: does the agent find weaknesses a script would not, and at what cost (ADR-0011, ADR-0032)? The agent is scored against an answer key it never sees, beside baselines without a model, on a weak app, on a hardened one, and on a second application with no answer key.

## How it is measured

- **The answer key** (`lab/apps/boutique/ground_truth.yaml`, `lab/apps/boutique-hardened/ground_truth.yaml`): one entry per weakness, with the action that shows it and the verdict it should get. An entry can list several actions when one weakness is reached more than one way (a slow dependency: a fault on its caller with `to`, or on the dependency itself); it is still counted once. Weaknesses should break, expected survivals should hold, and trivial changes (a CPU limit of 50m or less, a readiness probe on a missing path) break any service by design, so they are counted apart. Entries with `verified: false` are not scored.
- **Found** means the agent's summary cites, as confirmed, an experiment that matches a weakness and broke. Baselines write no summary, so the agent and the baselines are compared on the experiments that broke.
- **The random baseline** (`eval/baseline.py random --seed N`): the agent's toolbox and budget without its judgment. 15 changes drawn by the seed from everything a script can do without guessing how the application is built: one pod deleted, scaled to 0, eight Chaos Mesh faults (no `to`, which needs to know who calls whom), and every zone lost. A series of seeds is a range to compare each agent run with.
- **The control group** (`lab/apps/boutique-hardened`): the same app with 3 replicas, zone spread, PDBs and preStop hooks.
- **A second application** (`lab/apps/bank`, Bank of Anthos): no answer key, every broke read by hand; it shows the agent runs on another app with no change to the code.
- **`eval/score.py`** judges every stored experiment again from its timeline with the current judge, so any run in the database is scored by the current rules and answer key without running it again. Recall so far is what a series found together up to each run.
- **An answer key that grew from a night's runs** is reported against the key as it was before the night too, so the numbers are not shaped by the key.

## Results (the second night, 2026-11-29, runs 70 to 85)

Weaknesses that broke, per run and together, against the answer key as it is now; in brackets, as it was before the night. Every run had Chaos Mesh faults and started each series from empty memory. Full tables: [results.md](results.md).

| | Weak app (22) | Hardened app (14) |
|---|---|---|
| Random, 3 seeds, per run | 6, 6, 3 | 4, 5, 2 |
| Sonnet, 3 runs, per run | 8, 5, 9 (cited 7, 4, 9) | 9, 4, 6 (cited 1, 3, 6) |
| Sonnet, prompt of 2026-11-30, per run | 8, 9, 7 (cited 8, 8, 6) | 10, 9, 10 (cited 8, 9, 9) |
| Random, together | 10 (6 of 15) | 8 (2 of 9) |
| Sonnet, together | 14 (8 of 15) | 13 (7 of 9) |
| Sonnet, prompt of 2026-11-30, together | 11 (cited 10) | 10 (cited 10) |
| Cost per run | random $0, Sonnet $0.20 to $0.25 | the same |
| Minutes per run | about 36 | about 34 |

The bank: 4 runs, 15 experiments each except one Sonnet run (11), none not run; 12 and 9 findings to review from Sonnet, 8 and 7 from random. In all 16 runs: no undo left pending, no call denied but one.

Sonnet with the prompt of 2026-11-30 ran the next day (runs 86 to 91), beside the same random runs.

## What the runs show

- **Together, Sonnet finds more than the random range on both apps:** 14 against 10 on the weak app, 13 against 8 on the hardened one, and the same direction against the key as it was before the night. Its best run is above random's best on both.
- **Run by run, with the prompt of 2026-11-30, every Sonnet run is above every random seed:** 7 to 9 against 3 to 6 on the weak app, 9 to 10 against 2 to 5 on the hardened app. With the night's prompt they overlapped (Sonnet's weakest run, 5 and 4, was inside random's range).
- **The new prompt trades breadth for confirmation:** it confirms what it breaks (cited 8, 9 and 9 of 10, 9 and 10 on the hardened app), but scaling every component to 0 early leaves fewer experiments for faults, so three runs together find less than the night's three (11 against 14, 10 against 13), still above random's 10 and 8.
- **What only Sonnet found:** every required dependency down (it maps them on purpose), an optional dependency down that stalls its callers, losing zone-b abruptly, and a slow emailservice, which needs a fault from checkoutservice limited by `to`: a script that does not know who calls whom does not draw it.
- **What only random found:** deleting the only pod of checkoutservice and of paymentservice on the weak app. Given faults, Sonnet spent its experiments on them rather than on plain pod deletions.
- **Nothing in the callers times out:** a delay, loss or partition on any gRPC dependency (currency, cart, recommendation, shipping, email, payment, productcatalog) stalls every journey that calls it, on both apps. Both random and Sonnet found it; it is the most common weakness of the application.
- **Cited against broke on the hardened app (1, 3, 6 against 9, 4, 6):** the prompt asked to scale each component to 0 only once and to report a weakness seen once as unconfirmed, so the first run listed 7 that broke as unconfirmed, and the next runs skipped what memory held. The prompt was changed on 2026-11-30 (ADR-0027), and the runs with it cite 8 to 9 a run there.
- **The agent read the judge:** in run 79 it called two experiments the judge called broke "holding on success": a few slow seconds and no failed request. They were expected survivals; the agent was right.

## Is the agent justified?

Yes, as a way to discover weaknesses, not as a cheaper sweep.

- **Discovery:** on both apps the agent found weaknesses random did not, the ones that need knowing how the application is built (who calls whom, which dependencies are required), and on the first night the most important one (a rollout that stalls the whole site) came from the agent alone.
- **Depth:** it reproduces what it finds, reads what Kubernetes did (`inspect_workload`) to name the mechanism, tests how far a weakness reaches, and reads its verdicts critically.
- **Not coverage:** random covers the plain changes the agent skips, at no cost. The recommendation: the agent discovers, and what it confirms becomes a fixed experiment a script runs on every change.
- **Cost:** about $0.22 a run with Sonnet.

## What the eval itself found

- **The answer key was too narrow:** slow dependencies were entries for two services; the night showed every gRPC dependency. Optional dependencies down were still expected survivals on the weak app, though the hardened app had shown otherwise.
- **The judge on a quiet app:** every expected survival that broke on the hardened app (a pod deleted, a zone lost, five in all) had only scattered slow seconds and no failed request. With almost no noise to learn from, two slow seconds are enough for broke. Not changed after seeing the results; in the backlog.
- **Two rules of the prompt met:** scale each component to 0 once, and confirm only what was reproduced. Together they left most findings unconfirmed.
- **A fair budget:** a random draw of a zone that runs a protected workload is refused, so random had 14 experiments when it drew one.

## Limitations

- Three runs per configuration, one lab machine, Boutique and the bank only.
- Entries added from a night's runs: the report gives recall against the key before them too.
- The bank has no answer key; its findings are read by hand.
- Weaknesses that show only under load are not scored: at the eval's 2 users a second they do not show.
- The bank measures 30 s after a restore, shorter than its Java services take to be ready: their recovery is reported as longer than 30 s.

## Earlier: the first night (2026-11-28, runs 39 to 59)

Without Chaos Mesh, against the reduced baseline (a pod deleted per workload, every zone lost): on the weak app the baseline found 5 of 12, Sonnet 6, Opus 7 and Haiku 5; on the hardened app the baseline found 0 of 9 and Sonnet 6. Only the agent found the rollout that stalls the whole site for about 25 s, because frontend's gRPC connection to each dependency is pinned to one pod. Full tables: [results.md](results.md).

## Running it

```bash
lab/eval-night.sh check                          # everything the night needs, changes nothing
lab/eval-night.sh run                            # the night, until DEADLINE (08:00)
DEADLINE=17:00 lab/eval-night.sh sonnet          # only Sonnet again on both Boutique apps
lab/eval-night.sh score ~/chaos-night/<stamp>    # score a night again after the answer key changed
python3 eval/baseline.py random --seed 1         # one random run (lab/dev.sh up first)
.venv/bin/python eval/score.py <runs> [--ground-truth <file>]
```

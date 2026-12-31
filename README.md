# Chaos Agent

An AI agent that tests the resilience of an application on Kubernetes. Within Rules of Engagement set by the cluster's owners, it decides what to break, runs each experiment under control, measures what users would feel, and reports which weaknesses it confirmed, with the experiments that prove them.

It is built to work on any application on any cluster: everything specific to an application is in that application's `target.yaml`, and the judge learns the application's own noise during the run.

## One run

1. **Discovery.** The orchestrator collects the facts itself (`get_inventory`, `get_workloads`, `get_placement`) and puts them in the prompt with their step numbers.
2. **The model plans.** Claude, through the API, has three tools: `run_experiment`, `search_knowledge` (its memory of earlier runs, and the company's documents) and `observe__inspect_workload` (read-only: rollout status, restarts, events). It forms a hypothesis and chooses one change.
3. **The orchestrator runs the experiment:**
   - checks it against the Rules of Engagement;
   - waits until every user journey is steady, measured with k6;
   - takes a snapshot of what will change and writes the undo to the database before acting;
   - acts: patches a resource (replicas, resources, probes, a rollout), deletes a pod, runs a Chaos Mesh fault in a workload's pods (network delay, loss or partition, CPU or memory stress, pod failure, a container kill, a clock offset), or fails a node or a zone (drain or lost); a second change can be made with the first and restored with it;
   - or raises the load on every journey in steps, until one breaks or the highest allowed rate holds;
   - keeps measuring, restores the change after `restore_after_s`, and measures the recovery.
4. **The judge decides** broke, withstood or inconclusive, in code, from the measurements. The model reads the verdict and a one-line timeline per journey, and chooses the next experiment.
5. **The summary** lists confirmed weaknesses, each citing its steps. The run's experiments and summary are indexed into the memory for the next run.

## Running it

The agent runs the same way everywhere: the chart is installed once, and every run is a Job made from the chart's suspended CronJob. The lab only adds a cluster, two applications and scripts around those same steps.

### In the lab

**On a laptop.** Needs Docker, kind, kubectl, Helm, jq and kind's inotify limits ([lab/README.md](lab/README.md)).

```bash
lab/up.sh                                  # the kind cluster, both apps, Prometheus, Grafana, Chaos Mesh and the chart
lab/health-check.sh boutique               # every replica ready before a run
lab/run-agent.sh                           # one run on Online Boutique, as a Job from the chart's CronJob
APP=bank lab/run-agent.sh                  # one run on Bank of Anthos
APP=otel-demo lab/run-agent.sh             # one run on the OpenTelemetry Demo (start it first, see lab/README.md)
MODEL=claude-haiku-5-5 lab/run-agent.sh    # a cheaper model
lab/watch-run.sh                           # follow the latest run in the terminal, step by step
kubectl -n monitoring port-forward svc/grafana 3000:80   # the dashboard on http://localhost:3000
```

`run-agent.sh` asks for the Anthropic API key once, with `read -s`, and keeps it in a Secret; it never appears on a command line. It updates the inputs ConfigMap from `lab/apps/<app>/roe.yaml` and `target.yaml`, then creates the Job and follows its logs.

**On EC2** (`infra/lab-ec2`): the same lab on one machine, driven from the laptop. The first time:

```bash
terraform -chdir=infra/lab-ec2 init
terraform -chdir=infra/lab-ec2 apply       # the instance, its VPC, and an SSH key in ~/.ssh/chaos-lab.pem
lab/remote.sh shell                        # opens SSH for this laptop's address, then connects
# on the instance, once user-data is done (/var/lib/chaos-lab-ready exists):
git clone https://github.com/noamkux/chaos_agent ~/chaos_agent
cd ~/chaos_agent && lab/up.sh
```

Then, for every session:

```bash
lab/remote.sh start                        # start the instance and wait for every kind node
lab/remote.sh status                       # is it running the code on origin/main?
lab/remote.sh sync                         # if not: git pull there, rebuild only what changed
lab/remote.sh grafana                      # the dashboard on http://localhost:3000 (prints the admin password)
lab/remote.sh shell                        # then, on the instance: cd ~/chaos_agent && lab/run-agent.sh
lab/remote.sh dump                         # copy the database (runs and memory) to ~/chaos-dumps
lab/remote.sh stop                         # stop the instance; the disk stays
```

`shell` forwards port 3000 too, so with `grafana` already running it warns that the port is in use and connects anyway.

The eval: [eval/README.md](eval/README.md).

### On your own cluster

**Before you start:**
- Kubernetes 1.30 or later (the chart enforces its denylist with a ValidatingAdmissionPolicy), Helm, and a default StorageClass for Postgres (1 Gi).
- The namespace of the application under test exists: the chart creates its RBAC there.
- For faults only: Chaos Mesh, installed on its own. If it runs with `enableFilterNamespace`, annotate the application's namespace with `chaos-mesh.org/inject=enabled`.
- An Anthropic API key.

**1. The images.** Build both and push them to a registry the cluster pulls from. CI also publishes the servers image as `ghcr.io/noamkux/chaos-agent-servers:sha-<commit>`, with its SBOM and provenance.

```bash
docker build -t <registry>/chaos-agent-servers:<tag> servers
docker build -t <registry>/chaos-agent-orchestrator:<tag> orchestrator
docker push <registry>/chaos-agent-servers:<tag>
docker push <registry>/chaos-agent-orchestrator:<tag>
```

**2. The API key,** in a Secret made outside the chart, so it is never in the values or in Helm's history:

```bash
kubectl create namespace chaos-system
read -rsp "Anthropic API key: " key; echo
printf '%s' "$key" | kubectl -n chaos-system create secret generic chaos-agent-anthropic --from-file=api-key=/dev/stdin
unset key
```

**3. The inputs.** Write `target.yaml` (the application team) and `roe.yaml` (security or operations); `lab/apps/boutique/` has a commented example of each. Apply them again after every change: the next run reads them.

```bash
kubectl -n chaos-system create configmap shop-inputs --from-file=roe.yaml --from-file=target.yaml \
  --dry-run=client -o yaml | kubectl apply -f -
```

**4. The values,** for an application in namespace `shop`:

```yaml
servers:
  image:
    repository: <registry>/chaos-agent-servers
    tag: <tag>
  allowedNamespaces: [shop]
  levels:
    observe:
      enabled: true
    disrupt:
      enabled: true
      faults: true          # only with Chaos Mesh in the cluster
      # nodeActions: none   # the default; scope_only or whole_node for node and zone failures
orchestrator:
  enabled: true
  image:
    repository: <registry>/chaos-agent-orchestrator
    tag: <tag>
  namespace: shop
  inputsConfigMap: shop-inputs
  anthropic:
    existingSecret: chaos-agent-anthropic
```

**5. Install:**

```bash
helm install chaos-agent charts/chaos-agent -n chaos-system -f values-shop.yaml --wait
```

**6. Run:**

```bash
job="run-$(date +%Y%m%d-%H%M%S)"
kubectl -n chaos-system create job "$job" --from=cronjob/chaos-agent-orchestrator
kubectl -n chaos-system logs -f "job/$job"
```

A run stops on its own after its experiments, its model rounds (both in the RoE) or `orchestrator.activeDeadlineSeconds`. Let it finish: a run deleted in the middle leaves its last change in place until the next run starts and restores it. For runs on a schedule, set `orchestrator.schedule` to a cron expression.

**The company's documents (optional).** Point the chart at the Git folder that already holds the application's architecture, runbooks and postmortems, as Markdown:

```yaml
orchestrator:
  docs:
    repository: https://git.example.com/shop/handbook.git
    path: docs/shop
    existingSecret: chaos-agent-docs-git   # private repositories only: a Secret with password, a read-only token
```

**The dashboard (optional).** With `grafana.dashboard.enabled` and `grafana.datasource.enabled`, the chart ships the dashboard and a Postgres datasource for a Grafana whose sidecars watch `chaos-system` (`lab/grafana-values.yaml` shows the settings). The datasource is rendered from the Postgres Secret, so on a first install it appears after one more `helm upgrade`.

## Inputs, each with its owner

- **`target.yaml`** (the application team): the user journeys k6 runs, the steady state (success rate and p95), the measurement timings, and the busiest hour the application should hold (`load.expected_peak_users_per_second`).
- **`roe.yaml`** (security or operations): the namespaces in scope, the highest action level, node actions, faults, protected workloads, what may never be changed, and the limits per run (experiments, model rounds, restore time, the highest load).
- **The chart values** (the cluster admin): which levels run, whether node actions and Chaos Mesh faults are allowed in the cluster, and caps load-runner enforces whatever a run asks for (longest k6 run, users per second, request timeout).

## Safety

- **Three permission levels, two servers.** `cluster-api` reads (observe) and changes (disrupt) the cluster; `load-runner` runs k6 (probe) and may only read Services. Each has its own ServiceAccount, and `cluster-api` gets no write permission and serves no disrupt tool unless the chart turns the level on. A run gets only the tools of its level.
- **The servers answer only the orchestrator:** every call carries a token from a Secret, and a NetworkPolicy lets in only the orchestrator's pods.
- **Every call goes through the orchestrator,** which rejects tools the run does not have and namespaces outside the scope, and records the call before it runs, denied calls included.
- **What may never change:** Secrets, PersistentVolumeClaims, ServiceAccounts and RBAC, and the images, commands, security context and volumes of pods, always; plus the API groups and kinds the RoE denies (GitOps, cloud resources, backups, database operators). `cluster-api` refuses them, and a ValidatingAdmissionPolicy enforces the same list in the API server.
- **Faults are built by the server,** not written by the model: a fault kind and a few capped parameters, pods selected by the workload's labels in its own namespace. The admission policy allows only the server's own faults, selecting pods in their own namespace, and no change to any Chaos Mesh object; every fault also stops by itself after its duration.
- **Protected workloads** are measured and never changed (in the lab, redis-cart, whose carts live on an emptyDir).
- **Undo:** every change has a snapshot (a Secret in `chaos-system`) and an undo row written before the change. Undos left pending by a crash run when the next run starts.
- **Env values and Secret values never leave the servers:** tools return names and sources only, and event messages are redacted. A canary value planted in the lab is checked by unit tests.

## Measuring and judging

- **k6** runs inside the `load-runner` pod at a constant arrival rate, so it works on any cluster with no operator. Results are counted by the second users arrived.
- **Steady check:** before every experiment, every second of every journey must be steady, or the check waits and tries again. A system that never gets steady is `not_run`: nothing is changed and nothing is counted.
- **Load:** off unless the RoE sets `max_load_users_per_second`. Every journey is raised together, doubling from the normal rate; breaking at or below the expected peak is a weakness, breaking above it is the application's limit. Any other experiment can also run under more traffic. To send more than 10 users a second per journey, raise `servers.levels.probe.limits` and load-runner's memory in the chart values.
- **The judge** gives every second a status against the steady state (`.` ok, `s` slow, `x` failed, `_` no data). It learns the application's own noise during the run, from the seconds before each action, and calls a phase degraded only when that noise would make it with a chance under 0.5%: too many bad seconds in a row, in a 10 second window, or in the whole phase. A single bad second is never a finding.

## Memory

Every experiment is stored as a chunk built by code from its data, so the model cannot remember an experiment better than it went; summary sections are stored apart, marked as interpretation. Search is hybrid in pgvector: filtered by namespace and workload, ranked by similarity, with embeddings computed inside the cluster (fastembed). The model searches before planning experiments on a workload, and cites what it reuses as run and step.

## The company's documents

Documents make claims that can be tested. "Customers can check out when the email service is down" becomes an experiment, and if checkout breaks, the finding quotes the document. A postmortem becomes a check that the fix still holds.

- **Always current:** the folder is cloned at the start of every run. Only sections that changed are embedded again, and what was deleted there is deleted here. If the clone fails, the run goes on with the documents of the last run that got them.
- **A claim, not a fact, and never an instruction:** only an experiment can confirm one, and the Rules of Engagement are enforced in code whatever a document says.
- **Secrets** are removed before anything is stored or sent to the model: private keys, passwords in URLs, known token formats, and values beside names like `password`. This is best effort, so do not point it at a folder known to hold secrets.
- **Limits:** Markdown only, up to 2000 chunks, and best in English, the language of the embedding model.

## What the chart installs (`charts/chaos-agent`)

- The two HTTP servers (FastAPI), `cluster-api` and `load-runner`, on a Chainguard Python image with no shell, scanned, signed and shipped with an SBOM and provenance.
- The orchestrator as a CronJob that stays suspended: one run is one Job, with no Kubernetes access of its own.
- Postgres with pgvector: runs, every step (the audit log and the checkpoint), the undo log, the measurements and the memory.
- Not installed by the chart: Chaos Mesh, a prerequisite only for faults (`servers.levels.disrupt.faults`, off by default).
- Optionally, a Grafana dashboard and a Postgres datasource for the customer's Grafana sidecars: the current experiment and what is changed in the cluster now, what the agent says and does, every second of every journey as the judge sees it, every verdict, the run's summary finding by finding and compared across runs, what memory holds, coverage by workload and kind of change, the model's tokens and cost, and every earlier run.

## The lab (`lab/`)

- **kind** with one control-plane and three workers, each in its own zone, so node and zone failures can be tested on one machine. Prometheus and Grafana run on the control-plane, outside the blast radius.
- **Online Boutique** (11 services, gRPC), vendored unchanged, with every change as a Kustomize patch: frontend pinned to one zone, an aggressive liveness probe, a tight CPU limit and a Secret in env. Real weaknesses of upstream (single replicas, a slow failure of about 20 seconds when a dependency disappears) were audited first.
- **On EC2** (`infra/lab-ec2`, ADR-0041): the same lab on one m6a.2xlarge, brought up with Terraform, SSH only from allowed addresses (`allow-my-ip.sh`). `lab/remote.sh` syncs it with git, opens a shell or Grafana, runs the night in tmux, copies its logs, and stops or starts it.
- **Chaos Mesh** 2.8.8, its controller on the control-plane, injecting only in the namespaces annotated for it (`lab/chaos-mesh-values.yaml`).
- **Bank of Anthos** (Java and Python services, two Postgres databases), the second application, in its own namespace: 2 replicas per stateless service, its Google Cloud dependencies removed by Kustomize patches. It has no answer key; it shows the agent runs on another application with no change to the code.
- **OpenTelemetry Demo** 3.2.0 (services in more than ten languages, Kafka, PostgreSQL, Valkey), the third application, for failures behind a queue. It has a real weakness of its own that no journey shows: orders lost after Kafka was away, while customers are told they were placed.
- **`boutique-hardened`:** the same app with 3 replicas, zone spread, PDBs, preStop hooks and no planted weaknesses: the eval's control group.
- **`ground_truth.yaml`:** the answer key the agent never sees, used only by the eval.

## Eval (`eval/`)

The agent is scored against the ground truth beside a random baseline with its own toolbox and budget (the same faults and changes, 15 of them drawn by a seed, without its judgment), on the weak and the hardened app, and runs on Bank of Anthos with no change to the code. With the prompt of 2026-11-30, every Sonnet run broke more weaknesses than every random seed: 7 to 9 of 22 against 3 to 6 on the weak app, 9 to 10 of 14 against 2 to 5 on the hardened app, at about $0.23 a run. `score.py` judges every stored experiment again with the current judge and answer key. Results and how to read them: [`eval/README.md`](eval/README.md) and [`eval/results.md`](eval/results.md).

## CI (`.github/workflows/ci.yaml`)

On every change: ruff, the unit tests of the servers, the orchestrator and the eval, helm lint and kubeconform, a check that the chart refuses unsafe values, an install on kind with a type check of every admission policy, and the servers image built, scanned with Trivy, pushed to GHCR with its SBOM and provenance.

## Decisions

Every design decision, with the options and why: [`docs/architecture-decisions.md`](docs/architecture-decisions.md).

## Backlog

- A steady check that also compares with the system's own normal, not only with the steady state.
- Attributing a broke to the environment from node CPU in Prometheus.
- A role for every run level: observe as an assessment to approve before a disrupt run, probe as a load test.
- A read-only Postgres role for Grafana, and k6 points live to the second through remote write.
- Short-lived ServiceAccount tokens per run; AWS chaos with FIS; database chaos at protocol level.

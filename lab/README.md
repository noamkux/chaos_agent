# The lab

A kind cluster with three zones and three applications, where the chart is installed and run the way a customer would. It runs the same on a laptop and on one EC2 instance (`infra/lab-ec2`). How to bring it up and start a run: [Running it](../README.md#running-it) in the main README.

## The cluster

- `kind-config.yaml`: one control-plane and three workers, each labeled with its own `topology.kubernetes.io/zone` (zone-a, zone-b, zone-c), so node and zone failures can be tested on one machine. The chaos agent, Postgres, Prometheus, Grafana and the Chaos Mesh controller run on the control-plane, out of reach of the failures the agent runs.
- `up.sh`: creates the cluster, checks the zones, deploys Boutique and the bank, and installs Prometheus, Grafana, Chaos Mesh and the chart. Safe to run again: every step skips or upgrades what is already there.
- `chaos-agent-values.yaml`: the chart's values for the lab (every application's namespace in scope, every level, node actions and faults on).
- `chaos-mesh-values.yaml`, `prometheus-values.yaml`, `grafana-values.yaml`: the prerequisites, as a customer would have them. Grafana loads the chart's dashboard and datasource through its sidecars.

## The applications (`apps/`)

Each has the two inputs the agent reads, `target.yaml` and `roe.yaml`, and an answer key the agent never sees, `ground_truth.yaml`, used only by the eval. Upstream manifests are vendored unchanged in `upstream/`; every change is a Kustomize patch.

- `boutique`: Online Boutique, the main application, with planted weaknesses (frontend pinned to one zone, an aggressive liveness probe, a tight CPU limit, a Secret in env).
- `boutique-hardened`: the same application with 3 replicas, zone spread, PDBs and preStop hooks: the eval's control group.
- `bank`: Bank of Anthos, the second application, 2 replicas per stateless service.
- `otel-demo`: the OpenTelemetry Demo 3.2.0, for failures behind a queue: orders go to accounting through Kafka. Not started by `up.sh`, since the three together crowd the machine.

To test `otel-demo`, make room, start it, and stop it when done:

```bash
kubectl -n bank scale deployment,statefulset --all --replicas=0
kubectl apply -k lab/apps/otel-demo
TIMEOUT=600 lab/health-check.sh otel-demo   # the first time pulls every image
APP=otel-demo lab/run-agent.sh
kubectl -n otel-demo scale deployment --all --replicas=0
kubectl apply -k lab/apps/bank
```

## Scripts

| Script | What it does |
|---|---|
| `up.sh` | Brings up the whole lab, or upgrades it |
| `health-check.sh [namespace]` | Waits until every Deployment and StatefulSet has all its replicas ready |
| `run-agent.sh` | One run as a Job from the chart's CronJob (`APP=bank`, `MODEL=...`, `DOCS=off` for a run without the app's documents) |
| `watch-run.sh [run_id]` | Follows a run in the terminal, step by step, from Postgres |
| `remote.sh` | Drives the EC2 lab from the laptop: `start`, `status`, `sync`, `shell`, `grafana`, `night`, `logs`, `dump`, `stop` |
| `eval-night.sh` | The overnight eval: `check`, `run`, `sonnet`, `score` ([eval/README.md](../eval/README.md)) |
| `demo.sh` | One experiment the dashboard shows in about three minutes: CPU stress in currencyservice under load |
| `check-faults.sh` | Checks that every kind of Chaos Mesh fault really acts, in about 3 minutes |
| `dev.sh` | Port-forwards for running the orchestrator from the laptop, and `load servers\|orchestrator` to build an image into the cluster |
| `dependency-check.sh` | The first manual experiment: each Boutique dependency scaled to 0 in turn |

## Installing kind on Ubuntu

```bash
KIND_VERSION=v0.32.0

cd /tmp
curl -fLO "https://github.com/kubernetes-sigs/kind/releases/download/${KIND_VERSION}/kind-linux-amd64"
curl -fLO "https://github.com/kubernetes-sigs/kind/releases/download/${KIND_VERSION}/kind-linux-amd64.sha256sum"

sha256sum -c kind-linux-amd64.sha256sum
sudo install -m 0755 kind-linux-amd64 /usr/local/bin/kind

kind version
```

kind nodes share the host's inotify limits, and `up.sh` refuses to start below `fs.inotify.max_user_watches = 524288` and `fs.inotify.max_user_instances = 512`. Raise them in `/etc/sysctl.d/99-kind.conf`, then `sudo sysctl --system`.

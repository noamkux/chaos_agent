#!/usr/bin/env bash
# Creates the chaos-lab kind cluster, verifies zones, deploys the lab's applications, and installs
# Prometheus, Grafana, the chart's images and the chaos-agent chart. Safe to run again: every step skips
# or upgrades what is already there, so it also brings up a fresh machine (infra/lab-ec2).
set -euo pipefail

CLUSTER_NAME="chaos-lab"
ZONE_LABEL="topology.kubernetes.io/zone"
PROMETHEUS_CHART_VERSION="30.0.0"
GRAFANA_CHART_VERSION="12.5.0"
CHAOS_MESH_CHART_VERSION="2.8.8"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
CHAOS_NAMESPACE="chaos-system"

# 1. Prerequisites
for tool in docker kind kubectl helm jq; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "ERROR: $tool is not installed" >&2
    exit 1
  fi
done

# kind nodes share the host's inotify limits; low values make pods fail randomly
# i notify is a mechanisem where process ask the kernal for a notifecation when a file is opend
min_watches=524288
min_instances=512
watches=$(sysctl -n fs.inotify.max_user_watches)
instances=$(sysctl -n fs.inotify.max_user_instances)

if [ "$watches" -lt "$min_watches" ] || [ "$instances" -lt "$min_instances" ]; then
  echo "ERROR: inotify limits too low (watches=$watches, instances=$instances)" >&2
  echo "Fix: see https://kind.sigs.k8s.io/docs/user/known-issues/#pod-errors-due-to-too-many-open-files" >&2
  exit 1
fi

# 2. Create the cluster only if it doesn't exist yet
if kind get clusters 2>/dev/null | grep -qx "$CLUSTER_NAME"; then
  echo "Cluster $CLUSTER_NAME already exists, skipping creation"
else
  kind create cluster --config "$SCRIPT_DIR/kind-config.yaml" --wait 120s
fi

kubectl config use-context "kind-$CLUSTER_NAME" >/dev/null
kubectl wait --for=condition=Ready nodes --all --timeout=120s

# 3. Verify: every worker has a zone, and there are exactly 3 distinct zones
zones=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' --no-headers \
  -o custom-columns='ZONE:.metadata.labels.topology\.kubernetes\.io/zone')

if echo "$zones" | grep -q '<none>'; then
  echo "ERROR: a worker node has no $ZONE_LABEL label" >&2
  exit 1
fi

zone_count=$(echo "$zones" | sort -u | wc -l)
if [ "$zone_count" -ne 3 ]; then
  echo "ERROR: expected 3 zones, found $zone_count" >&2
  exit 1
fi

# 3b. The applications under test, before the chart: the chart creates its RBAC in their namespaces.
kubectl apply -k "$REPO_DIR/lab/apps/boutique"
kubectl apply -k "$REPO_DIR/lab/apps/bank"
# otel-demo only as an empty namespace: with the other two, the three applications crowd the machine. Start it
# with kubectl apply -k lab/apps/otel-demo when it is the one to test.
kubectl apply -f "$REPO_DIR/lab/apps/otel-demo/namespace.yaml"

# 4. Prometheus (simulates the target's existing monitoring)
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts \
  --force-update >/dev/null
helm repo update prometheus-community >/dev/null

helm upgrade --install prometheus prometheus-community/prometheus \
  --namespace monitoring --create-namespace \
  --version "$PROMETHEUS_CHART_VERSION" \
  -f "$SCRIPT_DIR/prometheus-values.yaml" \
  --wait --timeout 5m

# 4b. Grafana (simulates the target's existing Grafana); it loads the chart's dashboard from chaos-system.
helm repo add grafana-community https://grafana-community.github.io/helm-charts --force-update >/dev/null
helm repo update grafana-community >/dev/null
helm upgrade --install grafana grafana-community/grafana \
  --namespace monitoring --create-namespace \
  --version "$GRAFANA_CHART_VERSION" \
  -f "$SCRIPT_DIR/grafana-values.yaml" \
  --wait --timeout 5m

# 4c. The chart's images, built here and loaded into the control-plane, if it does not have them yet.
for image in servers orchestrator; do
  if ! docker exec "$CLUSTER_NAME-control-plane" crictl images -o json \
      | jq -e --arg i "chaos-agent-$image:dev" '[.images[].repoTags[]] | any(endswith("/" + $i))' >/dev/null; then
    "$SCRIPT_DIR/dev.sh" load "$image"
  fi
done

# 4d. Chaos Mesh, the engine of the agent's faults: a prerequisite of the chart, installed the way a
# customer would (lab/chaos-mesh-values.yaml). Its controller runs on the control-plane, its daemon on
# every worker.
helm repo add chaos-mesh https://charts.chaos-mesh.org --force-update >/dev/null
helm repo update chaos-mesh >/dev/null
helm upgrade --install chaos-mesh chaos-mesh/chaos-mesh \
  --namespace chaos-mesh --create-namespace \
  --version "$CHAOS_MESH_CHART_VERSION" \
  -f "$SCRIPT_DIR/chaos-mesh-values.yaml" \
  --wait --timeout 10m

# 5. chaos-agent chart (installed the same way a customer would, with lab-specific values)
helm upgrade --install chaos-agent "$REPO_DIR/charts/chaos-agent" \
  --namespace "$CHAOS_NAMESPACE" --create-namespace \
  -f "$SCRIPT_DIR/chaos-agent-values.yaml" \
  --wait --timeout 5m

# A new release creates the Postgres Secret during the install; the Grafana datasource is rendered from
# it (lookup), so one more upgrade adds it.
helm upgrade chaos-agent "$REPO_DIR/charts/chaos-agent" \
  --namespace "$CHAOS_NAMESPACE" -f "$SCRIPT_DIR/chaos-agent-values.yaml" --wait --timeout 5m

echo "Lab $CLUSTER_NAME is ready:"
kubectl get nodes -L "$ZONE_LABEL"
kubectl -n monitoring get pods -o wide
kubectl -n "$CHAOS_NAMESPACE" get pods -o wide

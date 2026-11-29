"""Disrupt tools: change the system under test, always after a snapshot that can restore it. Called only by the orchestrator."""
import base64
import json
import os
import re
import uuid
from typing import Any

from kubernetes.client.exceptions import ApiException
from mcp.server.mcpserver.exceptions import ToolError

from kubernetes import client

from k8s import CONTROL_PLANE_LABEL, core, dynamic_client, namespaced_kinds, serialize
from scope import check_scope

# Kinds that can never be changed: data that cannot be restored, and credentials and permissions.
# Everything else, custom resources included, may be patched.
DENIED_KINDS = {
    "core/Secret", "core/PersistentVolumeClaim", "core/ServiceAccount",
    "rbac.authorization.k8s.io/Role", "rbac.authorization.k8s.io/RoleBinding",
}

# Fields a patch may never contain, at any depth: they would run other code or gain privileges.
FORBIDDEN_FIELDS = {
    "image", "command", "args", "securityContext", "serviceAccountName", "serviceAccount",
    "automountServiceAccountToken", "hostNetwork", "hostPID", "hostIPC", "volumes",
}

# Snapshots hold full objects, env values included, so they stay in Kubernetes as Secrets in the
# server's own namespace: never in the database and never shown to the agent.
SNAPSHOT_NAMESPACE = os.environ.get("POD_NAMESPACE", "chaos-system")
SNAPSHOT_LABEL = "chaos-agent.io/snapshot"


def resource_for(kind):
    """The dynamic resource of any namespaced kind that is not denied, or a ToolError."""
    if kind in DENIED_KINDS:
        raise ToolError(f"kind '{kind}' can never be changed")
    resource = namespaced_kinds().get(kind)
    if resource is None:
        raise ToolError(f"kind '{kind}' is not a namespaced kind served by this cluster")
    return resource


def api_error(action, error):
    """A ToolError with the status and reason only; the body can echo parts of the object."""
    return ToolError(f"{action}: {error.status} {error.reason}")


def forbidden_fields(value):
    """Every forbidden field name found anywhere in a patch."""
    found = set()
    if isinstance(value, dict):
        for key, inner in value.items():
            if key in FORBIDDEN_FIELDS:
                found.add(key)
            found |= forbidden_fields(inner)
    elif isinstance(value, list):
        for inner in value:
            found |= forbidden_fields(inner)
    return found


def clean(obj):
    """The object as it can be written back: without status and server-managed metadata."""
    obj.pop("status", None)
    for field in ("resourceVersion", "uid", "creationTimestamp", "generation", "managedFields", "selfLink"):
        obj["metadata"].pop(field, None)
    return obj


def snapshot_resource(namespace: str, kind: str, name: str) -> dict[str, Any]:
    """Save the full object before it is changed. Returns the snapshot id and the resourceVersion the patch must match."""
    check_scope(namespace)
    resource = resource_for(kind)
    try:
        obj = dynamic_client.get(resource, name=name, namespace=namespace).to_dict()
    except ApiException as error:
        raise api_error(f"read {kind} {name}", error)
    version = obj["metadata"]["resourceVersion"]
    snapshot_id = f"chaos-undo-{uuid.uuid4().hex[:12]}"
    body = {"metadata": {"name": snapshot_id, "labels": {SNAPSHOT_LABEL: "true"}},
            "type": "Opaque",
            "stringData": {"kind": kind, "object": json.dumps(clean(obj))}}
    try:
        core.create_namespaced_secret(SNAPSHOT_NAMESPACE, body)
    except ApiException as error:
        raise api_error("save snapshot", error)
    return {"snapshot_id": snapshot_id, "resource_version": version}


def patch_resource(namespace: str, kind: str, name: str, patch: dict[str, Any],
                   resource_version: str) -> dict[str, Any]:
    """Apply a strategic merge patch, only if the object has not changed since its snapshot."""
    check_scope(namespace)
    resource = resource_for(kind)
    found = forbidden_fields(patch)
    if found:
        raise ToolError(f"a patch may not contain {sorted(found)}")
    if set(patch.get("metadata", {})) - {"labels", "annotations"}:
        raise ToolError("in metadata, a patch may change only labels and annotations")
    # resourceVersion in the patch is a precondition: the API server rejects it if the object changed.
    body = {**patch, "metadata": {**patch.get("metadata", {}), "resourceVersion": resource_version}}
    try:
        result = dynamic_client.patch(resource, body=body, name=name, namespace=namespace,
                                      content_type="application/strategic-merge-patch+json")
    except ApiException as error:
        if error.status != 415:
            raise api_error(f"patch {kind} {name}", error)
        # Custom resources do not support strategic merge; a JSON merge patch replaces lists whole.
        try:
            result = dynamic_client.patch(resource, body=body, name=name, namespace=namespace,
                                          content_type="application/merge-patch+json")
        except ApiException as error:
            raise api_error(f"patch {kind} {name}", error)
    return {"kind": kind, "name": name, "resource_version": result.metadata.resourceVersion}


def restore_snapshot(snapshot_id: str) -> dict[str, Any]:
    """Put an object back exactly as it was in its snapshot, then delete the snapshot."""
    try:
        secret = core.read_namespaced_secret(snapshot_id, SNAPSHOT_NAMESPACE)
    except ApiException as error:
        raise api_error(f"read snapshot {snapshot_id}", error)
    if (secret.metadata.labels or {}).get(SNAPSHOT_LABEL) != "true":
        raise ToolError(f"'{snapshot_id}' is not a snapshot")
    kind = base64.b64decode(secret.data["kind"]).decode()
    obj = json.loads(base64.b64decode(secret.data["object"]))
    namespace, name = obj["metadata"]["namespace"], obj["metadata"]["name"]
    check_scope(namespace)
    resource = resource_for(kind)
    try:
        current = dynamic_client.get(resource, name=name, namespace=namespace)
        obj["metadata"]["resourceVersion"] = current.metadata.resourceVersion
        dynamic_client.replace(resource, body=obj, name=name, namespace=namespace)
        core.delete_namespaced_secret(snapshot_id, SNAPSHOT_NAMESPACE)
    except ApiException as error:
        raise api_error(f"restore {kind} {name}", error)
    return {"restored": f"{kind} {name}", "namespace": namespace}


def delete_pod(namespace: str, kind: str, name: str) -> dict[str, Any]:
    """Delete one running pod of a workload, found by the workload's selector. Its controller replaces it."""
    check_scope(namespace)
    resource = resource_for(kind)
    try:
        workload = dynamic_client.get(resource, name=name, namespace=namespace).to_dict()
        labels = (workload.get("spec", {}).get("selector") or {}).get("matchLabels")
        if not labels:
            raise ToolError(f"{kind} {name} has no spec.selector.matchLabels to find its pods")
        selector = ",".join(f"{key}={value}" for key, value in labels.items())
        pods = core.list_namespaced_pod(namespace, label_selector=selector).items
        running = sorted(pod.metadata.name for pod in pods if pod.status.phase == "Running")
        if not running:
            raise ToolError(f"{kind} {name} has no running pod")
        core.delete_namespaced_pod(running[0], namespace)
    except ApiException as error:
        raise api_error(f"delete a pod of {kind} {name}", error)
    return {"deleted_pod": running[0], "running_before": len(running)}


# Faults run by Chaos Mesh (ADR-0015), in the pods of one workload while it keeps running unchanged:
# network (delay, loss, partition, bandwidth, corrupt, duplicate), stress (CPU, memory), pod (failure: the
# pods stay unavailable and are not replaced; container_kill: the process dies and restarts in place),
# and time (the pods' clock moved). The object is built here from a few parameters, never written by the
# caller, so a fault selects only the pods of one workload in scope, and its duration stops it even if
# nothing deletes it. Its name is chosen by the caller, so the undo can be written before it exists.
FAULT_KINDS = {"network": "chaos-mesh.org/NetworkChaos", "stress": "chaos-mesh.org/StressChaos",
               "pod": "chaos-mesh.org/PodChaos", "time": "chaos-mesh.org/TimeChaos"}
FAULT_NAME = re.compile(r"^chaos-fault-[0-9a-f]{12}$")
FAULT_LABEL = "chaos-agent.io/fault"
# Chaos Mesh stops a fault after its duration: the time it should last and this, in case it is never
# deleted (the orchestrator stopped before its restore).
FAULT_GRACE_S = 30
MAX_FAULT_S = 600
MAX_LATENCY_MS = 5000
MAX_STRESS_WORKERS = 4
MAX_STRESS_MEMORY_MB = 1024
MAX_PERCENT = 100
MAX_TIME_OFFSET_S = 24 * 3600
PARAMS = {
    "network": {"action", "latency", "jitter", "loss", "percent", "rate_kbps", "pods"},
    "stress": {"cpu_workers", "cpu_load", "memory_workers", "memory_mb", "pods"},
    "pod": {"action", "pods"},
    "time": {"offset", "pods"},
}
NETWORK_ACTIONS = ("delay", "loss", "partition", "bandwidth", "corrupt", "duplicate")


def offset_seconds(text):
    """A clock offset such as +1h, -30m or 90s in seconds, or None if it is not one."""
    match = re.fullmatch(r"([+-]?)(\d+)(s|m|h)", str(text).strip())
    if not match:
        return None
    value = int(match.group(2)) * {"s": 1, "m": 60, "h": 3600}[match.group(3)]
    return -value if match.group(1) == "-" else value


def milliseconds(text):
    """A duration such as 300ms or 1.5s in milliseconds, or None if it is not one."""
    value = str(text).strip()
    for suffix, factor in (("ms", 1), ("s", 1000)):
        if value.endswith(suffix):
            try:
                number = float(value[: -len(suffix)])
            except ValueError:
                return None
            return number * factor if number >= 0 else None
    return None


def whole(value, low, high):
    """value if it is a whole number from low to high, else None."""
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else None


def fault_spec(fault, params, selector, target_selector, duration_s, container=None):
    """The spec of a Chaos Mesh object for one fault, from the caller's parameters, or a ToolError.
    container is the workload's first container, for a container_kill."""
    if fault not in FAULT_KINDS:
        raise ToolError(f"fault must be one of {sorted(FAULT_KINDS)}")
    unknown = set(params) - PARAMS[fault]
    if unknown:
        raise ToolError(f"a {fault} fault takes only {sorted(PARAMS[fault])}, not {sorted(unknown)}")
    if not whole(duration_s, 1, MAX_FAULT_S):
        raise ToolError(f"a fault lasts 1 to {MAX_FAULT_S} seconds")
    pods = params.get("pods", "all")
    if pods not in ("all", "one"):
        raise ToolError("pods must be all or one")
    spec = {"mode": pods, "selector": selector, "duration": f"{duration_s + FAULT_GRACE_S}s"}
    if target_selector is not None and fault != "network":
        raise ToolError("to is only for a network fault")
    if fault == "pod":
        action = {"failure": "pod-failure", "container_kill": "container-kill"}.get(params.get("action"))
        if action is None:
            raise ToolError("a pod fault's action is failure or container_kill")
        spec["action"] = action
        if action == "container-kill":
            # One kill: the duration only keeps the object until it is deleted.
            spec["containerNames"] = [container]
        return spec
    if fault == "time":
        offset = offset_seconds(params.get("offset", ""))
        if offset is None or offset == 0 or abs(offset) > MAX_TIME_OFFSET_S:
            raise ToolError("offset moves the clock by up to 24h, such as +1h, -30m or 90s")
        return {**spec, "timeOffset": f"{offset}s"}
    if fault == "stress":
        stressors = {}
        if "cpu_workers" in params or "cpu_load" in params:
            workers, load = whole(params.get("cpu_workers", 1), 1, MAX_STRESS_WORKERS), whole(params.get("cpu_load", 100), 1, 100)
            if not workers or not load:
                raise ToolError(f"cpu_workers is 1 to {MAX_STRESS_WORKERS} and cpu_load 1 to 100 (percent of a CPU each)")
            stressors["cpu"] = {"workers": workers, "load": load}
        if "memory_workers" in params or "memory_mb" in params:
            workers, size = whole(params.get("memory_workers", 1), 1, MAX_STRESS_WORKERS), whole(params.get("memory_mb", 256), 1, MAX_STRESS_MEMORY_MB)
            if not workers or not size:
                raise ToolError(f"memory_workers is 1 to {MAX_STRESS_WORKERS} and memory_mb 1 to {MAX_STRESS_MEMORY_MB}")
            stressors["memory"] = {"workers": workers, "size": f"{size}MB"}
        if not stressors:
            raise ToolError("a stress fault needs cpu_workers and cpu_load, or memory_workers and memory_mb")
        return {**spec, "stressors": stressors}
    action = params.get("action")
    if action not in NETWORK_ACTIONS:
        raise ToolError(f"a network fault's action is one of {', '.join(NETWORK_ACTIONS)}")
    spec["action"] = action
    if action == "delay":
        latency, jitter = milliseconds(params.get("latency", "")), milliseconds(params.get("jitter", "0ms"))
        if latency is None or not 0 < latency <= MAX_LATENCY_MS or jitter is None or jitter > latency:
            raise ToolError(f"latency is above 0 and at most {MAX_LATENCY_MS}ms, jitter at most the latency, such as 300ms and 50ms")
        spec["delay"] = {"latency": f"{latency:g}ms", "jitter": f"{jitter:g}ms"}
    elif action == "loss":
        loss = whole(params.get("loss"), 1, 100)
        if not loss:
            raise ToolError("loss is a whole percent of packets, 1 to 100")
        spec["loss"] = {"loss": str(loss)}
    elif action in ("corrupt", "duplicate"):
        percent = whole(params.get("percent"), 1, MAX_PERCENT)
        if not percent:
            raise ToolError(f"{action} needs percent, a whole percent of packets, 1 to 100")
        spec[action] = {action: str(percent)}
    elif action == "bandwidth":
        rate = whole(params.get("rate_kbps"), 1, 1_000_000)
        if not rate:
            raise ToolError("bandwidth needs rate_kbps, 1 to 1000000")
        # buffer and limit as Chaos Mesh's examples have them; only the rate is the caller's.
        spec["bandwidth"] = {"rate": f"{rate}kbps", "limit": 20971520, "buffer": 10000}
    elif target_selector is None:
        raise ToolError("a partition needs to: the workload it is cut off from")
    if target_selector is not None:
        # Only the traffic of this workload to that one: the rest of the network is untouched.
        # direction from, not to: Chaos Mesh filters by the pods' IPs, and a caller's packets to a Service
        # carry its ClusterIP inside the caller's pod (kube-proxy translates it on the node), so with to
        # nothing matched, while Chaos Mesh still reported the fault injected. from acts on the replies of
        # the target's pods, which carry the caller's own pod IP: the caller sees the same slow or cut off
        # dependency (tested on the lab: 2 s of delay gave 4 s through the Service with from, 0.01 s with to).
        spec |= {"direction": "from", "target": {"mode": "all", "selector": target_selector}}
    return spec


def pod_selector(namespace, kind, name):
    """A Chaos Mesh selector for the pods of one workload (its namespace and its matchLabels), and the
    name of its first container."""
    try:
        workload = dynamic_client.get(resource_for(kind), name=name, namespace=namespace).to_dict()
    except ApiException as error:
        raise api_error(f"read {kind} {name}", error)
    spec = workload.get("spec", {})
    labels = (spec.get("selector") or {}).get("matchLabels")
    if not labels:
        raise ToolError(f"{kind} {name} has no spec.selector.matchLabels to find its pods")
    containers = ((spec.get("template") or {}).get("spec") or {}).get("containers") or [{}]
    return {"namespaces": [namespace], "labelSelectors": labels}, containers[0].get("name")


def create_fault(namespace: str, kind: str, name: str, fault: str, params: dict[str, Any], duration_s: int,
                 fault_name: str, to: str | None = None) -> dict[str, Any]:
    """Start a Chaos Mesh fault in the pods of one workload: network (delay, loss, partition, bandwidth, corrupt, duplicate; to limits it to the traffic to another workload of the same kind), stress (CPU, memory), pod (failure, container_kill) or time (a clock offset). It stops by itself 30 s after duration_s. fault_name is chaos-fault- and 12 hex digits, chosen by the caller so its undo can be written first."""
    check_scope(namespace)
    if not FAULT_NAME.match(str(fault_name)):
        raise ToolError("fault_name must be chaos-fault- and 12 hex digits")
    selector, container = pod_selector(namespace, kind, name)
    target = pod_selector(namespace, kind, to)[0] if to else None
    spec = fault_spec(fault, params or {}, selector, target, duration_s, container)
    fault_kind = FAULT_KINDS[fault]
    resource = namespaced_kinds().get(fault_kind)
    if resource is None:
        raise ToolError(f"{fault_kind} is not served by this cluster: Chaos Mesh is not installed")
    body = {"apiVersion": "chaos-mesh.org/v1alpha1", "kind": fault_kind.split("/")[1],
            "metadata": {"name": fault_name, "namespace": namespace, "labels": {FAULT_LABEL: "true"}},
            "spec": spec}
    try:
        dynamic_client.create(resource, body=body, namespace=namespace)
    except ApiException as error:
        raise api_error(f"create {fault_kind}", error)
    return {"fault_kind": fault_kind, "fault_name": fault_name, "namespace": namespace, "spec": spec}


def delete_fault(namespace: str, fault_kind: str, fault_name: str) -> dict[str, Any]:
    """Stop a fault created by create_fault. A fault already gone (stopped by its duration, or deleted) is done."""
    check_scope(namespace)
    if fault_kind not in FAULT_KINDS.values():
        raise ToolError(f"'{fault_kind}' is not a fault kind")
    if not FAULT_NAME.match(str(fault_name)):
        raise ToolError("fault_name must be chaos-fault- and 12 hex digits")
    resource = namespaced_kinds().get(fault_kind)
    if resource is None:
        raise ToolError(f"{fault_kind} is not served by this cluster")
    try:
        obj = dynamic_client.get(resource, name=fault_name, namespace=namespace).to_dict()
    except ApiException as error:
        if error.status == 404:
            return {"deleted": False, "fault_name": fault_name}
        raise api_error(f"read {fault_kind} {fault_name}", error)
    if (obj["metadata"].get("labels") or {}).get(FAULT_LABEL) != "true":
        raise ToolError(f"'{fault_name}' was not created by the chaos agent")
    try:
        dynamic_client.delete(resource, name=fault_name, namespace=namespace)
    except ApiException as error:
        if error.status != 404:
            raise api_error(f"delete {fault_kind} {fault_name}", error)
    return {"deleted": True, "fault_name": fault_name}


# Node actions, set by the cluster admin in the chart values (mcp.levels.disrupt.nodeActions):
# none, scope_only (cordon, and evict only pods in the allowed namespaces), or whole_node (evict every
# pod on the node, and the lost-node taint, which cannot be limited to a namespace).
NODE_ACTIONS = os.environ.get("NODE_ACTIONS", "none")
# Every taint this server adds starts with this prefix, and the admission policy allows it to add or
# remove no other taint.
TAINT_PREFIX = "chaos-agent.io/"
# NoExecute removes, at once, every pod without a matching toleration: a node lost without warning.
LOST_TAINT = {"key": TAINT_PREFIX + "node-lost", "effect": "NoExecute"}


def node_to_fail(name, whole_node):
    """The node, after the checks every node action needs. Refuses a control-plane node, and for an
    action that reaches every pod on the node, a node where the chaos agent itself runs: if its
    servers or database were evicted, nothing would be left to restore the node."""
    if NODE_ACTIONS not in ("scope_only", "whole_node"):
        raise ToolError("node actions are not enabled for this server (mcp.levels.disrupt.nodeActions)")
    if whole_node and NODE_ACTIONS != "whole_node":
        raise ToolError("this action reaches every pod on the node, which needs nodeActions: whole_node")
    try:
        node = core.read_node(name)
        if CONTROL_PLANE_LABEL in (node.metadata.labels or {}):
            raise ToolError(f"node {name} is a control-plane node")
        if whole_node:
            ours = core.list_namespaced_pod(SNAPSHOT_NAMESPACE, field_selector=f"spec.nodeName={name}").items
            if ours:
                raise ToolError(f"node {name} runs the chaos agent itself ({SNAPSHOT_NAMESPACE})")
    except ApiException as error:
        raise api_error(f"read node {name}", error)
    return node


def cordon_node(node: str) -> dict[str, Any]:
    """Mark a node unschedulable, so no new pod lands on it. Returns whether it already was, for the restore."""
    current = node_to_fail(node, whole_node=False)
    was_unschedulable = bool(current.spec.unschedulable)
    try:
        core.patch_node(node, {"spec": {"unschedulable": True},
                               "metadata": {"resourceVersion": current.metadata.resource_version}})
    except ApiException as error:
        raise api_error(f"cordon {node}", error)
    return {"node": node, "was_unschedulable": was_unschedulable}


def taint_node_lost(node: str) -> dict[str, Any]:
    """Add the lost-node NoExecute taint: every pod without a matching toleration is removed at once,
    from every namespace, and PodDisruptionBudgets are not consulted, as when a node dies."""
    current = node_to_fail(node, whole_node=True)
    taints = [serialize(t) for t in current.spec.taints or []]
    if not any(t["key"] == LOST_TAINT["key"] for t in taints):
        taints.append(LOST_TAINT)
    try:
        # Taints have no merge key: the list is sent whole, with resourceVersion as a precondition.
        core.patch_node(node, {"spec": {"taints": taints},
                               "metadata": {"resourceVersion": current.metadata.resource_version}})
    except ApiException as error:
        raise api_error(f"taint {node}", error)
    return {"node": node, "taint": f"{LOST_TAINT['key']}:{LOST_TAINT['effect']}"}


def evict_pods(node: str, namespaces: list[str] | None = None) -> dict[str, Any]:
    """Evict the pods on a node through the Eviction API, as kubectl drain does: PodDisruptionBudgets are
    respected, and a pod they protect is reported as blocked, not retried. Only the pods in the given
    namespaces, or every pod on the node when namespaces is left out (needs nodeActions: whole_node).
    DaemonSet pods and static pods are left alone, as kubectl drain leaves them."""
    node_to_fail(node, whole_node=namespaces is None)
    for namespace in namespaces or []:
        check_scope(namespace)
    selector = f"spec.nodeName={node}"
    try:
        if namespaces is None:
            pods = core.list_pod_for_all_namespaces(field_selector=selector).items
        else:
            pods = [p for ns in namespaces for p in core.list_namespaced_pod(ns, field_selector=selector).items]
    except ApiException as error:
        raise api_error(f"list pods on {node}", error)
    result = {"node": node, "evicted": [], "blocked_by_pdb": [], "failed": {}}
    for pod in pods:
        owner = next((o for o in pod.metadata.owner_references or [] if o.controller), None)
        static = "kubernetes.io/config.mirror" in (pod.metadata.annotations or {})
        if (owner and owner.kind == "DaemonSet") or static or pod.metadata.deletion_timestamp:
            continue
        name = f"{pod.metadata.namespace}/{pod.metadata.name}"
        eviction = client.V1Eviction(metadata=client.V1ObjectMeta(name=pod.metadata.name,
                                                                  namespace=pod.metadata.namespace))
        try:
            core.create_namespaced_pod_eviction(pod.metadata.name, pod.metadata.namespace, eviction)
            result["evicted"].append(name)
        except ApiException as error:
            if error.status == 429:
                result["blocked_by_pdb"].append(name)
            else:
                result["failed"][name] = f"{error.status} {error.reason}"
    return result


def restore_node(node: str, was_unschedulable: bool) -> dict[str, Any]:
    """Undo a node action: remove every taint this server added, and make the node schedulable again
    unless it was already unschedulable before. Works whatever nodeActions is, so a change can always
    be undone. Evicted pods do not move back: only a descheduler moves running pods."""
    try:
        current = core.read_node(node)
    except ApiException as error:
        if error.status == 404:
            # An autoscaler (Karpenter, Cluster Autoscaler) removed the drained node: nothing is left to undo.
            return {"node": node, "node_gone": True}
        raise api_error(f"restore {node}", error)
    try:
        taints = [serialize(t) for t in current.spec.taints or []]
        kept = [t for t in taints if not t["key"].startswith(TAINT_PREFIX)]
        core.patch_node(node, {"spec": {"unschedulable": was_unschedulable, "taints": kept or None},
                               "metadata": {"resourceVersion": current.metadata.resource_version}})
    except ApiException as error:
        raise api_error(f"restore {node}", error)
    return {"node": node, "unschedulable": was_unschedulable, "taints_removed": len(taints) - len(kept)}

"""The disrupt server's guards without a cluster: forbidden fields, what a snapshot keeps, and the node
actions' checks, evictions and restore."""
from types import SimpleNamespace as NS

import pytest
from kubernetes.client.exceptions import ApiException
from mcp.server.mcpserver.exceptions import ToolError

import disrupt


@pytest.mark.parametrize("patch, found", [
    ({"spec": {"replicas": 0}}, set()),
    ({"spec": {"template": {"spec": {"containers": [{"name": "web", "image": "evil"}]}}}}, {"image"}),
    ({"spec": {"template": {"spec": {"hostNetwork": True, "volumes": [{"hostPath": {"path": "/"}}]}}}},
     {"hostNetwork", "volumes"}),
    ({"spec": {"template": {"spec": {"containers": [{"name": "web", "resources": {"limits": {"cpu": "20m"}},
                                                     "env": [{"name": "A", "value": "b"}]}]}}}}, set()),
])
def test_forbidden_fields(patch, found):
    assert disrupt.forbidden_fields(patch) == found


def test_clean_keeps_what_can_be_written_back():
    obj = {"metadata": {"name": "web", "labels": {"a": "b"}, "uid": "1", "resourceVersion": "7",
                        "managedFields": [], "creationTimestamp": "x", "generation": 3},
           "spec": {"replicas": 2}, "status": {"readyReplicas": 2}}
    assert disrupt.clean(obj) == {"metadata": {"name": "web", "labels": {"a": "b"}}, "spec": {"replicas": 2}}


def node(labels=None, taints=None):
    return NS(metadata=NS(labels=labels or {}, resource_version="7"),
              spec=NS(unschedulable=None, taints=taints))


class SimpleCluster:
    """What the cluster fixture holds: the nodes, and every patch sent to them."""
    def __init__(self, nodes, patches):
        self.nodes, self.patches = nodes, patches


@pytest.fixture
def cluster(monkeypatch):
    """Nodes a1 (a worker) and cp (control-plane); the chaos agent's own pod runs on a2."""
    nodes = {"a1": node({"topology.kubernetes.io/zone": "zone-a"}), "a2": node(),
             "cp": node({"node-role.kubernetes.io/control-plane": ""})}
    patches = []

    def read_node(name):
        if name not in nodes:
            raise ApiException(status=404, reason="Not Found")
        return nodes[name]

    monkeypatch.setattr(disrupt.core, "read_node", read_node)
    monkeypatch.setattr(disrupt.core, "patch_node", lambda name, body: patches.append((name, body)))
    monkeypatch.setattr(disrupt.core, "list_namespaced_pod",
                        lambda ns, field_selector: NS(items=[1] if field_selector.endswith("a2") else []))
    return SimpleCluster(nodes, patches)


@pytest.mark.parametrize("mode, node_name, whole, message", [
    ("none", "a1", False, "not enabled"),
    ("scope_only", "a1", True, "whole_node"),
    ("whole_node", "cp", False, "control-plane"),
    # Evicting the agent's own servers would leave nothing to restore the node.
    ("whole_node", "a2", True, "runs the chaos agent itself"),
])
def test_node_guards(cluster, monkeypatch, mode, node_name, whole, message):
    monkeypatch.setattr(disrupt, "NODE_ACTIONS", mode)
    with pytest.raises(ToolError, match=message):
        disrupt.node_to_fail(node_name, whole_node=whole)


def test_cordon_records_the_state_before(cluster, monkeypatch):
    monkeypatch.setattr(disrupt, "NODE_ACTIONS", "scope_only")
    assert disrupt.cordon_node("a1") == {"node": "a1", "was_unschedulable": False}
    assert cluster.patches == [("a1", {"spec": {"unschedulable": True}, "metadata": {"resourceVersion": "7"}})]


def test_restore_removes_only_our_taints(cluster, monkeypatch):
    cluster.nodes["a1"].spec.taints = [NS(key="dedicated", effect="NoSchedule", value="gpu", time_added=None),
                                       NS(key="chaos-agent.io/node-lost", effect="NoExecute", value=None, time_added=None)]
    monkeypatch.setattr(disrupt, "serialize", lambda t: {k: v for k, v in vars(t).items() if v is not None})
    assert disrupt.restore_node("a1", was_unschedulable=False)["taints_removed"] == 1
    assert cluster.patches[-1][1]["spec"] == {"unschedulable": False,
                                              "taints": [{"key": "dedicated", "effect": "NoSchedule", "value": "gpu"}]}


def test_restore_of_a_removed_node_is_done(cluster):
    # An autoscaler removed the drained node: nothing is left to undo, and the run must not stop.
    assert disrupt.restore_node("gone", was_unschedulable=False) == {"node": "gone", "node_gone": True}


def test_evict_skips_daemonsets_and_static_pods_and_reports_pdbs(cluster, monkeypatch):
    monkeypatch.setattr(disrupt, "NODE_ACTIONS", "scope_only")

    def pod(name, owner=None, annotations=None):
        return NS(metadata=NS(namespace="shop", name=name, annotations=annotations, deletion_timestamp=None,
                              owner_references=[NS(kind=owner, controller=True)] if owner else None))

    pods = [pod("web-1", "ReplicaSet"), pod("web-2", "ReplicaSet"), pod("agent", "DaemonSet"),
            pod("static", annotations={"kubernetes.io/config.mirror": "x"})]
    monkeypatch.setattr(disrupt.core, "list_namespaced_pod", lambda ns, field_selector: NS(items=pods))

    def evict(name, namespace, body):
        if name == "web-2":
            raise ApiException(status=429, reason="Too Many Requests")

    monkeypatch.setattr(disrupt.core, "create_namespaced_pod_eviction", evict)
    result = disrupt.evict_pods("a1", ["shop"])
    assert result["evicted"] == ["shop/web-1"]
    assert result["blocked_by_pdb"] == ["shop/web-2"]
    with pytest.raises(ToolError, match="out of scope"):
        disrupt.evict_pods("a1", ["kube-system"])


SELECTOR = {"namespaces": ["shop"], "labelSelectors": {"app": "cart"}}
NAME = "chaos-fault-0123456789ab"
TARGET = {"namespaces": ["shop"], "labelSelectors": {"app": "redis"}}


def test_a_delay_to_one_workload():
    spec = disrupt.fault_spec("network", {"action": "delay", "latency": "300ms", "jitter": "0.05s"},
                              SELECTOR, TARGET, 60)
    assert spec == {"mode": "all", "selector": SELECTOR, "duration": "90s", "action": "delay",
                    "delay": {"latency": "300ms", "jitter": "50ms"},
                    "direction": "from", "target": {"mode": "all", "selector": TARGET}}


def test_a_stress_of_cpu_and_memory_on_one_pod():
    spec = disrupt.fault_spec("stress", {"cpu_workers": 2, "cpu_load": 80, "memory_mb": 128, "pods": "one"},
                              SELECTOR, None, 30)
    assert spec["mode"] == "one" and spec["duration"] == "60s"
    assert spec["stressors"] == {"cpu": {"workers": 2, "load": 80}, "memory": {"workers": 1, "size": "128MB"}}


@pytest.mark.parametrize("fault, params, target, duration, message", [
    ("disk", {}, None, 60, "fault must be one of"),
    ("network", {"action": "delay", "latency": "300ms", "externalTargets": ["1.1.1.1"]}, None, 60, "takes only"),
    ("network", {"action": "reorder"}, None, 60, "one of delay, loss"),
    ("network", {"action": "corrupt"}, None, 60, "corrupt needs percent"),
    ("network", {"action": "bandwidth", "rate_kbps": 0}, None, 60, "rate_kbps"),
    ("pod", {"action": "kill"}, None, 60, "failure or container_kill"),
    ("pod", {"action": "failure"}, TARGET, 60, "only for a network fault"),
    ("time", {"offset": "+48h"}, None, 60, "up to 24h"),
    ("time", {"offset": "soon"}, None, 60, "up to 24h"),
    ("network", {"action": "delay", "latency": "9s"}, None, 60, "at most 5000ms"),
    ("network", {"action": "delay", "latency": "100ms", "jitter": "200ms"}, None, 60, "jitter at most"),
    ("network", {"action": "loss", "loss": 0}, None, 60, "1 to 100"),
    ("network", {"action": "partition"}, None, 60, "needs to"),
    ("stress", {}, None, 60, "needs cpu_workers"),
    ("stress", {"cpu_workers": 9}, None, 60, "cpu_workers is 1 to 4"),
    ("stress", {"memory_mb": 4096}, None, 60, "memory_mb 1 to 1024"),
    ("stress", {"cpu_load": 50, "pods": "half"}, None, 60, "all or one"),
    ("stress", {"cpu_load": 50}, None, 0, "1 to 600 seconds"),
])
def test_faults_refused(fault, params, target, duration, message):
    with pytest.raises(ToolError, match=message):
        disrupt.fault_spec(fault, params, SELECTOR, target, duration)


class FakeDynamic:
    """The dynamic client for faults: one Deployment cart, Chaos Mesh objects created, read and deleted."""
    def __init__(self):
        self.objects = {}

    def get(self, resource, name, namespace):
        if resource == "deployments":
            return NS(to_dict=lambda: {"spec": {"selector": {"matchLabels": {"app": name}},
                                                "template": {"spec": {"containers": [{"name": "server"}]}}}})
        if name not in self.objects:
            raise ApiException(status=404, reason="Not Found")
        return NS(to_dict=lambda: self.objects[name])

    def create(self, resource, body, namespace):
        self.objects[body["metadata"]["name"]] = body

    def delete(self, resource, name, namespace):
        self.objects.pop(name)


@pytest.fixture
def faults(monkeypatch):
    fake = FakeDynamic()
    kinds = {"apps/Deployment": "deployments", "chaos-mesh.org/NetworkChaos": "networkchaos",
             "chaos-mesh.org/StressChaos": "stresschaos", "chaos-mesh.org/PodChaos": "podchaos",
             "chaos-mesh.org/TimeChaos": "timechaos"}
    monkeypatch.setattr(disrupt, "dynamic_client", fake)
    monkeypatch.setattr(disrupt, "namespaced_kinds", lambda: kinds)
    return fake


def test_a_fault_selects_only_the_workload_pods_and_is_deleted_once(faults):
    made = disrupt.create_fault("shop", "apps/Deployment", "cart", "network",
                                {"action": "loss", "loss": 30}, 60, NAME, to="redis")
    assert made["fault_name"] == NAME
    body = faults.objects[made["fault_name"]]
    assert body["kind"] == "NetworkChaos" and body["metadata"]["labels"] == {disrupt.FAULT_LABEL: "true"}
    assert body["spec"]["selector"] == {"namespaces": ["shop"], "labelSelectors": {"app": "cart"}}
    assert body["spec"]["target"]["selector"]["labelSelectors"] == {"app": "redis"}
    assert disrupt.delete_fault("shop", made["fault_kind"], made["fault_name"])["deleted"] is True
    # Gone already, as when Chaos Mesh stopped it by its duration: the undo is done, not failed.
    assert disrupt.delete_fault("shop", made["fault_kind"], made["fault_name"])["deleted"] is False


def test_only_faults_in_scope_and_made_by_the_agent(faults):
    with pytest.raises(ToolError, match="out of scope"):
        disrupt.create_fault("kube-system", "apps/Deployment", "cart", "stress", {"cpu_load": 50}, 60, NAME)
    with pytest.raises(ToolError, match="12 hex digits"):
        disrupt.create_fault("shop", "apps/Deployment", "cart", "stress", {"cpu_load": 50}, 60, "my-fault")
    with pytest.raises(ToolError, match="not a fault kind"):
        disrupt.delete_fault("shop", "apps/Deployment", "cart")
    faults.objects["chaos-fault-000000000000"] = {"metadata": {"name": "chaos-fault-000000000000", "labels": {}}}
    with pytest.raises(ToolError, match="not created by the chaos agent"):
        disrupt.delete_fault("shop", "chaos-mesh.org/NetworkChaos", "chaos-fault-000000000000")


def test_the_other_faults():
    assert disrupt.fault_spec("network", {"action": "bandwidth", "rate_kbps": 100}, SELECTOR, None, 60)["bandwidth"]["rate"] == "100kbps"
    assert disrupt.fault_spec("network", {"action": "corrupt", "percent": 10}, SELECTOR, None, 60)["corrupt"] == {"corrupt": "10"}
    failure = disrupt.fault_spec("pod", {"action": "failure", "pods": "one"}, SELECTOR, None, 60)
    assert failure["action"] == "pod-failure" and failure["mode"] == "one" and "containerNames" not in failure
    kill = disrupt.fault_spec("pod", {"action": "container_kill"}, SELECTOR, None, 60, container="server")
    assert kill["action"] == "container-kill" and kill["containerNames"] == ["server"]
    assert disrupt.fault_spec("time", {"offset": "-30m"}, SELECTOR, None, 60)["timeOffset"] == "-1800s"


def test_a_container_kill_names_the_workload_container(faults):
    made = disrupt.create_fault("shop", "apps/Deployment", "cart", "pod", {"action": "container_kill"}, 30, NAME)
    assert faults.objects[NAME]["kind"] == "PodChaos" and made["spec"]["containerNames"] == ["server"]

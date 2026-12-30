"""The HTTP layer without a cluster: what each role serves, the token, and how errors come back."""
import pytest
from fastapi.testclient import TestClient

import server

READS = {"observe__get_workloads", "observe__get_inventory", "observe__get_placement", "observe__inspect_workload"}
FAULTS = {"disrupt__create_fault", "disrupt__delete_fault"}


@pytest.fixture
def client():
    return TestClient(server.app, headers={"Authorization": "Bearer test-token"})


def test_cluster_api_only_reads_unless_disrupt_is_on():
    assert set(server.tools_of("cluster-api", False, False)) == READS
    # Faults alone turn nothing on: a fault is a change too.
    assert set(server.tools_of("cluster-api", False, True)) == READS


def test_cluster_api_serves_faults_only_when_they_are_on():
    without, with_faults = (set(server.tools_of("cluster-api", True, faults)) for faults in (False, True))
    assert "disrupt__patch_resource" in without and not without & FAULTS
    assert with_faults == without | FAULTS


def test_load_runner_never_serves_a_change():
    assert set(server.tools_of("load-runner", True, True)) == {"probe__measure_journeys"}


def test_unknown_role_does_not_start():
    with pytest.raises(ValueError, match="ROLE must be"):
        server.tools_of("observe", True, True)


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": "test-token"}])
def test_no_call_without_the_token(headers):
    anonymous = TestClient(server.app, headers=headers)
    assert anonymous.get("/tools").status_code == 401
    assert anonymous.post("/tools/observe__get_workloads", json={"namespace": "shop"}).status_code == 401


def test_the_schema_comes_from_the_type_hints(client):
    tools = {tool["name"]: tool for tool in client.get("/tools").json()}
    schema = tools["observe__inspect_workload"]["input_schema"]
    assert schema["type"] == "object"
    assert schema["required"] == ["namespace", "kind", "name"]
    assert tools["observe__inspect_workload"]["description"].startswith("What Kubernetes did")


@pytest.mark.parametrize("name, args, status, detail", [
    ("observe__nope", {}, 404, "no tool named"),
    ("observe__get_workloads", {}, 422, "namespace"),
    ("observe__get_workloads", {"namespace": "shop", "extra": 1}, 422, "extra"),
    ("observe__get_workloads", {"namespace": "kube-system"}, 400, "out of scope"),
])
def test_errors_say_what_was_wrong(client, name, args, status, detail):
    response = client.post(f"/tools/{name}", json=args)
    assert response.status_code == status
    assert detail in response.json()["detail"]


def test_a_result_comes_back_as_it_is(client, monkeypatch):
    def get_workloads(namespace: str) -> list[dict]:
        return [{"name": namespace}]

    monkeypatch.setitem(server.TOOLS, "observe__get_workloads", get_workloads)
    assert client.post("/tools/observe__get_workloads", json={"namespace": "shop"}).json() == [{"name": "shop"}]

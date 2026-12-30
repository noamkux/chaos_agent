"""The bridge to the servers, with a fake server: levels, the scope, errors and the token."""
import asyncio
import json

import httpx2
import pytest

import tools_client

TOOLS = {"cluster-api": ["observe__get_workloads", "disrupt__patch_resource"], "load-runner": ["probe__measure_journeys"]}


@pytest.fixture
def servers(monkeypatch):
    """Both servers answered in this process, and the steps recorded in a list instead of Postgres."""
    monkeypatch.setenv("SERVERS_TOKEN", "test-token")
    monkeypatch.setattr(tools_client, "SERVERS", {"observe": "http://cluster-api", "probe": "http://load-runner",
                                                  "disrupt": "http://cluster-api"})
    calls, outputs = [], []

    def answer(request):
        if request.headers.get("Authorization") != "Bearer test-token":
            return httpx2.Response(401, json={"detail": "missing or wrong token"})
        if request.url.path == "/tools":
            return httpx2.Response(200, json=[{"name": n, "description": "", "input_schema": {}}
                                              for n in TOOLS[request.url.host]])
        calls.append((request.url.host, request.url.path, json.loads(request.content)))
        if request.url.path.endswith("patch_resource"):
            return httpx2.Response(400, json={"detail": "kind 'core/Secret' can never be changed"})
        if request.url.path.endswith("measure_journeys"):
            return httpx2.Response(500, text="Internal Server Error")
        return httpx2.Response(200, json=[{"name": "web"}])

    connect = tools_client.connect

    def connect_to_fake(url):
        client = connect(url)
        client._transport = httpx2.MockTransport(answer)
        client._mounts = {}
        return client

    monkeypatch.setattr(tools_client, "connect", connect_to_fake)
    monkeypatch.setattr(tools_client.db, "start_step", lambda conn, run_id, name, args, allowed: (1, 7))
    monkeypatch.setattr(tools_client.db, "finish_step", lambda conn, step_id, output: outputs.append(output))
    return calls, outputs


def call(name, args, allowed=None):
    allowed = {name} if allowed is None else allowed
    return asyncio.run(tools_client.call_tool(None, 1, allowed, ["shop"], name, args))


@pytest.mark.parametrize("level, names", [
    ("observe", {"observe__get_workloads"}),
    ("probe", {"observe__get_workloads", "probe__measure_journeys"}),
    ("disrupt", {"observe__get_workloads", "probe__measure_journeys", "disrupt__patch_resource"}),
])
def test_a_run_gets_only_the_tools_of_its_level(servers, level, names):
    assert {t["name"] for t in asyncio.run(tools_client.load_tools(level))} == names


def test_a_level_the_chart_turned_off_stops_the_run(servers, monkeypatch):
    monkeypatch.setitem(TOOLS, "cluster-api", ["observe__get_workloads"])
    with pytest.raises(RuntimeError, match="no tools of level disrupt"):
        asyncio.run(tools_client.load_tools("disrupt"))


def test_a_call_goes_to_the_server_of_its_level(servers):
    calls, outputs = servers
    result = json.loads(call("observe__get_workloads", {"namespace": "shop"}))
    assert result == {"step": 7, "is_error": False, "content": [{"name": "web"}]}
    assert calls == [("cluster-api", "/tools/observe__get_workloads", {"namespace": "shop"})]
    assert outputs == [{"is_error": False, "content": [{"name": "web"}]}]


@pytest.mark.parametrize("name, message", [("disrupt__patch_resource", "can never be changed"),
                                           ("probe__measure_journeys", "Internal Server Error")])
def test_an_error_comes_back_as_a_result(servers, name, message):
    result = json.loads(call(name, {"namespace": "shop"}))
    assert result["is_error"] and message in result["content"]


@pytest.mark.parametrize("args, allowed", [({"namespace": "kube-system"}, None), ({"namespace": "shop"}, set())])
def test_a_denied_call_never_reaches_a_server(servers, args, allowed):
    calls, outputs = servers
    assert call("observe__get_workloads", args, allowed).startswith("DENIED")
    assert calls == [] and "denied" in outputs[0]


def test_a_wrong_token_stops_the_run(servers, monkeypatch):
    monkeypatch.setenv("SERVERS_TOKEN", "wrong")
    with pytest.raises(RuntimeError, match="refused SERVERS_TOKEN"):
        call("observe__get_workloads", {"namespace": "shop"})

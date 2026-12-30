"""The chaos agent's HTTP servers. One codebase, deployed once per role; each pod serves only its role's tools."""
import hmac
import inspect
import os
from typing import Annotated, Any

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import TypeAdapter, ValidationError, validate_call
from starlette.concurrency import run_in_threadpool

import disrupt
import k8s
import probe
from scope import ToolError

ROLE = os.environ["ROLE"]
# The secret the orchestrator sends with every call. No default: a server without one does not start.
TOKEN = os.environ["SERVERS_TOKEN"]
if not TOKEN:
    raise ValueError("SERVERS_TOKEN must not be empty")

# The only place that decides which tool belongs to which level (observe reads, probe sends traffic,
# disrupt changes things).
TOOLS_BY_LEVEL = {
    "observe": [k8s.get_workloads, k8s.get_inventory, k8s.get_placement, k8s.inspect_workload],
    "probe": [probe.measure_journeys],
    "disrupt": [disrupt.snapshot_resource, disrupt.patch_resource, disrupt.restore_snapshot,
                disrupt.delete_pod, disrupt.cordon_node, disrupt.taint_node_lost, disrupt.evict_pods,
                disrupt.restore_node],
}
# Faults need Chaos Mesh in the cluster, so the cluster admin turns them on in the chart values.
FAULT_TOOLS = [disrupt.create_fault, disrupt.delete_fault]


def tools_of(role, can_disrupt, can_fault):
    """The tools one role serves, by name. The name carries the level (disrupt__patch_resource), so the
    audit shows what was dangerous at a glance. What the chart turned off is not served at all."""
    if role == "load-runner":
        levels = {"probe": TOOLS_BY_LEVEL["probe"]}
    elif role == "cluster-api":
        levels = {"observe": TOOLS_BY_LEVEL["observe"]}
        if can_disrupt:
            levels["disrupt"] = TOOLS_BY_LEVEL["disrupt"] + (FAULT_TOOLS if can_fault else [])
    else:
        raise ValueError(f"ROLE must be cluster-api or load-runner, not '{role}'")
    return {f"{level}__{tool.__name__}": tool for level, tools in levels.items() for tool in tools}


TOOLS = tools_of(ROLE, os.environ.get("DISRUPT") == "true", os.environ.get("FAULTS") == "true")


def check_token(authorization: Annotated[str, Header()] = ""):
    """Reject a call without the shared token. compare_digest takes the same time however much of it is right."""
    if not hmac.compare_digest(authorization.encode(), f"Bearer {TOKEN}".encode()):
        raise HTTPException(401, "missing or wrong token")


# openapi_url=None: no public description of the tools at /docs and /openapi.json.
app = FastAPI(title=f"chaos-agent-{ROLE}", openapi_url=None, dependencies=[Depends(check_token)])


@app.get("/tools")
def list_tools() -> list[dict[str, Any]]:
    """Every tool this pod serves, with its description and the JSON schema of its arguments."""
    return [{"name": name, "description": tool.__doc__, "input_schema": TypeAdapter(tool).json_schema()}
            for name, tool in TOOLS.items()]


@app.post("/tools/{name}")
async def call_tool(name: str, args: dict[str, Any]) -> Any:
    """Run one tool with the arguments in the body. The arguments are checked against its type hints."""
    if name not in TOOLS:
        raise HTTPException(404, f"no tool named '{name}'")
    tool = validate_call(TOOLS[name])
    try:
        if inspect.iscoroutinefunction(TOOLS[name]):
            return await tool(**args)
        # In a thread: the Kubernetes client blocks, and a slow read must not hold up a restore.
        return await run_in_threadpool(tool, **args)
    except ValidationError as error:
        problems = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
        raise HTTPException(422, "; ".join(problems))
    except ToolError as error:
        raise HTTPException(400, str(error))


if __name__ == "__main__":
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8081")))

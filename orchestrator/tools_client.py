"""Bridge between the agent and the tool servers: filters tools by level and records every call."""
import json
import os

import httpx2

from storage import db

# For each run level, the tool levels it may use. Each level includes the ones below it.
ALLOWED_LEVELS = {
    "observe": ["observe"],
    "probe": ["observe", "probe"],
    "disrupt": ["observe", "probe", "disrupt"],
}

# Two servers: cluster-api reads and changes the cluster, load-runner runs k6. In the cluster the chart
# sets both addresses; on a laptop they default to lab/dev.sh's port-forwards.
CLUSTER_API = os.environ.get("CLUSTER_API_URL", "http://127.0.0.1:8081")
LOAD_RUNNER = os.environ.get("LOAD_RUNNER_URL", "http://127.0.0.1:8082")
# The server of each tool level; a tool's name starts with its level (disrupt__patch_resource).
SERVERS = {"observe": CLUSTER_API, "probe": LOAD_RUNNER, "disrupt": CLUSTER_API}

# A measurement answers only when k6 is done, minutes later; a server that is down is known at once.
TIMEOUT = httpx2.Timeout(900, connect=10)


def level_of(name):
    """The level a tool belongs to, from its name."""
    return name.partition("__")[0]


def connect(url):
    """An HTTP client for one server, with the token every call needs."""
    return httpx2.AsyncClient(base_url=url, timeout=TIMEOUT,
                             headers={"Authorization": f"Bearer {os.environ['SERVERS_TOKEN']}"})


def check_token(response):
    """A refused token is a wrong installation, not a tool's error: it stops the run."""
    if response.status_code == 401:
        raise RuntimeError(f"{response.url} refused SERVERS_TOKEN")


async def load_tools(max_level):
    """Return the tools the agent may see in this run, in the Claude API format."""
    allowed_levels = ALLOWED_LEVELS[max_level]
    tools = []
    for url in dict.fromkeys(SERVERS[level] for level in allowed_levels):
        async with connect(url) as client:
            response = await client.get("/tools")
        check_token(response)
        response.raise_for_status()
        tools += [tool for tool in response.json() if level_of(tool["name"]) in allowed_levels]
    missing = set(allowed_levels) - {level_of(tool["name"]) for tool in tools}
    if missing:
        raise RuntimeError(f"the run's level is {max_level}, and the servers offer no tools of level "
                           f"{', '.join(sorted(missing))}: turn them on in the chart values, or lower max_level")
    return tools


def result_content(response):
    """What the tool returned; for an error, its message."""
    try:
        body = response.json()
    except ValueError:
        return response.text
    return body["detail"] if response.is_error else body


async def call_tool(conn, run_id, allowed_tools, scope, name, args):
    """Check a call against the run's rules, execute it, record it."""
    denied = None
    if name not in allowed_tools:
        denied = f"tool '{name}' is not allowed in this run"
    elif "namespace" in args and args["namespace"] not in scope:
        denied = f"namespace '{args['namespace']}' is out of scope"

    step_id, step = db.start_step(conn, run_id, name, args, allowed=denied is None)

    if denied:
        db.finish_step(conn, step_id, {"denied": denied})
        return f"DENIED: {denied}"

    async with connect(SERVERS[level_of(name)]) as client:
        response = await client.post(f"/tools/{name}", json=args)
    check_token(response)

    output = {"is_error": response.is_error, "content": result_content(response)}
    db.finish_step(conn, step_id, output)
    return json.dumps({"step": step, **output})

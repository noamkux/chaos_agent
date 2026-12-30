"""Manual check of cluster-api in the lab: its tools, a call in scope, one out of scope, and one without the
token. Run lab/dev.sh up first, then eval "$(lab/dev.sh env)" for SERVERS_TOKEN."""
import json
import os

import httpx2

URL = "http://127.0.0.1:8081"
CANARY = "lab-fake-7f3c9a2e5b8d41f6"

with httpx2.Client(base_url=URL, headers={"Authorization": f"Bearer {os.environ['SERVERS_TOKEN']}"}) as client:
    print("tools:", [t["name"] for t in client.get("/tools").raise_for_status().json()])

    result = client.post("/tools/observe__get_workloads", json={"namespace": "boutique"}).raise_for_status()
    workloads = {w["name"]: w for w in result.json()}
    for w in workloads.values():
        print(w["kind"], w["name"], w["replicas"], [c["name"] for c in w["containers"]])

    # The planted weaknesses must be visible as facts: W1 affinity, W2 liveness, W4 env.
    print(json.dumps(workloads["frontend"].get("affinity"), indent=1))
    print(json.dumps(workloads["currencyservice"]["containers"][0].get("livenessProbe"), indent=1))
    print(json.dumps(workloads["checkoutservice"]["containers"][0].get("env"), indent=1))

    # The W4 canary must never appear anywhere in the tool output.
    print("canary leaked:", CANARY in result.text)

    denied = client.post("/tools/observe__get_workloads", json={"namespace": "kube-system"})
    print("kube-system:", denied.status_code, denied.text)

print("without the token:", httpx2.get(f"{URL}/tools").status_code)

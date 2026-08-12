import os, sys, requests
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

load_dotenv()
region = os.getenv("JAMF_REGION")
tenant_id = os.getenv("JAMF_TENANT_ID")
benchmark_id = sys.argv[1] if len(sys.argv) > 1 else "6a7968b7c2cc4289e9a67e97"
base = f"https://{region}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/{tenant_id}/benchmarks/{benchmark_id}"

token = requests.post(
    f"https://{region}.apigw.jamf.com/auth/token",
    data={
        "grant_type": "client_credentials",
        "client_id": os.getenv("JAMF_CLIENT_ID"),
        "client_secret": os.getenv("JAMF_CLIENT_SECRET"),
    },
).json()["access_token"]
auth = {"Authorization": f"Bearer {token}"}

meta = requests.get(base, headers=auth).json()
rules = requests.get(f"{base}/rules", params={"page-size": 500}, headers=auth).json()["results"]
failing_rules = [r for r in rules if r["failed"] > 0]


def failed_devices(rule):
    resp = requests.get(f"{base}/devices", params={"rule-id": rule["ruleId"], "rule-result": "FAILED", "page-size": 500}, headers=auth).json()
    return rule, resp.get("results", [])


devices = defaultdict(lambda: {"name": None, "rules": []})
with ThreadPoolExecutor(max_workers=10) as pool:
    for rule, results in pool.map(failed_devices, failing_rules):
        for d in results:
            devices[d["deviceId"]]["name"] = d["deviceName"] or d["deviceId"]
            devices[d["deviceId"]]["rules"].append((rule["ruleNumber"], rule["ruleTitle"]))

console = Console()
console.print(Panel(
    Text(meta["title"], style="bold white") + Text(
        f"\nFailed-rule breakdown per device  ·  baseline {meta['baselineId']}  ·  {meta['enforcementMode']}", style="dim"),
    title="Device Failure Report", border_style="cyan"))

if not devices:
    console.print(Text("No device failures found.", style="green"))
    sys.exit()

summary = Table(box=None, pad_edge=False)
summary.add_column("Device", style="bold")
summary.add_column("Failed rules", justify="right", style="red")
for did in sorted(devices, key=lambda d: -len(devices[d]["rules"])):
    summary.add_row(devices[did]["name"], str(len(devices[did]["rules"])))
console.print(Panel(summary, title="Summary", border_style="red", expand=False))

for did in sorted(devices, key=lambda d: -len(devices[d]["rules"])):
    dev = devices[did]
    t = Table(box=None, pad_edge=False, expand=True)
    t.add_column("§", justify="right", no_wrap=True, style="dim")
    t.add_column("Failed rule", overflow="fold")
    for num, title in sorted(dev["rules"], key=lambda x: [int(p) for p in x[0].split(".")]):
        t.add_row(num, title)
    console.print(Panel(t, title=f"[bold]{dev['name']}[/]  [red]{len(dev['rules'])} failed[/]",
                        subtitle=f"[dim]{did}[/]", border_style="red"))

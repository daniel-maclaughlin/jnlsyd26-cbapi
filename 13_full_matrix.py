import os, sys, requests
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
rules = requests.get(f"{base}/rules", params={"page-size": 500, "sort": "ruleNumber"}, headers=auth).json()["results"]


def rule_states(rule):
    resp = requests.get(f"{base}/devices", params={"rule-id": rule["ruleId"], "page-size": 500}, headers=auth).json()
    return rule, resp.get("results", [])


matrix, device_names = {}, {}
with ThreadPoolExecutor(max_workers=10) as pool:
    for rule, results in pool.map(rule_states, rules):
        matrix[rule["ruleId"]] = {d["deviceId"]: d["state"] for d in results}
        for d in results:
            device_names[d["deviceId"]] = d["deviceName"] or d["deviceId"]

device_ids = sorted(device_names, key=lambda d: device_names[d])
CELL = {"PASSED": "[green]✔[/]", "FAILED": "[red]✗[/]", "UNKNOWN": "[yellow]?[/]", None: "[dim]·[/]"}

console = Console(width=max(100, 30 + 10 * len(device_ids)))
console.print(Panel(
    Text(meta["title"], style="bold white") + Text(
        f"\nFull pass/fail matrix  ·  baseline {meta['baselineId']}  ·  {meta['enforcementMode']}  ·  {len(rules)} rules × {len(device_ids)} devices", style="dim"),
    title="Full Compliance Report", border_style="cyan"))

def short(name, width=12):
    return name if len(name) <= width else name[:width - 1] + "…"


table = Table(header_style="bold")
table.add_column("§", justify="right", no_wrap=True, style="dim", min_width=8)
table.add_column("Rule", overflow="ellipsis", no_wrap=True, max_width=48)
for did in device_ids:
    table.add_column(short(device_names[did]), justify="center", no_wrap=True)

totals = {did: {"PASSED": 0, "FAILED": 0, "UNKNOWN": 0} for did in device_ids}
for rule in rules:
    row = [rule["ruleNumber"], rule["ruleTitle"]]
    for did in device_ids:
        state = matrix[rule["ruleId"]].get(did)
        row.append(CELL[state])
        if state:
            totals[did][state] += 1
    table.add_row(*row)

foot = ["", "[bold]Totals[/]"]
for did in device_ids:
    t = totals[did]
    foot.append(f"[green]{t['PASSED']}✔[/] [red]{t['FAILED']}✗[/] [yellow]{t['UNKNOWN']}?[/]")
table.add_section()
table.add_row(*foot)

console.print(table)
console.print(Text("✔ passed   ✗ failed   ? unknown   · no data", style="dim"))

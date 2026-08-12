import os, sys, requests
from collections import defaultdict
from dotenv import load_dotenv
from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns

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
pct = requests.get(f"{base}/compliance-percentage", headers=auth).json()["compliancePercentage"]
rules = requests.get(f"{base}/rules", params={"page-size": 500, "sort": "failed:desc"}, headers=auth).json()["results"]

devices = max((r["numberOfDevices"] for r in rules), default=0)
passing = sum(1 for r in rules if r["passPercentage"] == 100)
failing = sum(1 for r in rules if r["passPercentage"] == 0)
partial = len(rules) - passing - failing


def bar(percentage, width=24):
    filled = round(percentage / 100 * width)
    color = "green" if percentage >= 80 else "yellow" if percentage >= 50 else "red"
    return Text("█" * filled + "░" * (width - filled), style=color)


overall_color = "green" if pct >= 80 else "yellow" if pct >= 50 else "red"
gauge = Group(
    Text(f"{pct:.0f}%", style=f"bold {overall_color}", justify="center"),
    bar(pct, 28),
    Text(f"{passing} passing · {partial} partial · {failing} failing", justify="center", style="dim"),
    Text(f"{len(rules)} rules across {devices} device(s)", justify="center", style="dim"),
)

sections = defaultdict(lambda: [0, 0])  # section -> [passed, total] device-checks
for r in rules:
    sec = r["ruleNumber"].split(".")[0]
    sections[sec][0] += r["passed"]
    sections[sec][1] += r["passed"] + r["failed"]

sec_table = Table(title="By CIS section", title_style="bold", box=None, pad_edge=False)
sec_table.add_column("§", justify="right")
sec_table.add_column("Compliance", justify="left")
sec_table.add_column("%", justify="right")
for sec in sorted(sections):
    p, t = sections[sec]
    sp = (p / t * 100) if t else 0
    sec_table.add_row(sec, bar(sp, 18), f"{sp:.0f}%")

console = Console()
console.print(Panel(
    Text(meta["title"], style="bold white") + Text(
        f"\nbaseline {meta['baselineId']}  ·  {meta['enforcementMode']}  ·  benchmark {benchmark_id}", style="dim"),
    title="Compliance Report", border_style="cyan"))
console.print(Columns([Panel(gauge, title="Overall", border_style=overall_color, width=40),
                       Panel(sec_table, border_style="blue")]))

table = Table(title="Rules — worst first", title_style="bold", header_style="bold", expand=True)
table.add_column("§", justify="right", no_wrap=True)
table.add_column("Rule", overflow="fold")
table.add_column("Pass", justify="center")
table.add_column("Result", justify="left")
for r in rules[:25]:
    pp = r["passPercentage"]
    mark = "[green]✔[/]" if pp == 100 else "[red]✗[/]" if pp == 0 else "[yellow]◑[/]"
    status = Text(f"{r['passed']}✓ {r['failed']}✗", style="dim")
    if r["unknown"]:
        status.append(f" {r['unknown']}?", style="dim cyan")
    table.add_row(r["ruleNumber"], r["ruleTitle"], f"{mark} {pp:.0f}%", status)
console.print(table)
if len(rules) > 25:
    console.print(Text(f"… {len(rules) - 25} more rules (sorted by failures)", style="dim italic"))

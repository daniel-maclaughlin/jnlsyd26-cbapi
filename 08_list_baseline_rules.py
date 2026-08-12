import os, sys, requests
from dotenv import load_dotenv

load_dotenv()
region = os.getenv("JAMF_REGION")
tenant_id = os.getenv("JAMF_TENANT_ID")
baseline_id = sys.argv[1]
args = sys.argv[2:]
odv_only = "odv" in args
os_version = next((int(a) for a in args if a.isdigit()), None)

token = requests.post(
    f"https://{region}.apigw.jamf.com/auth/token",
    data={
        "grant_type": "client_credentials",
        "client_id": os.getenv("JAMF_CLIENT_ID"),
        "client_secret": os.getenv("JAMF_CLIENT_SECRET"),
    },
).json()["access_token"]

rules = requests.get(
    f"https://{region}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/{tenant_id}/rules",
    params={"baselineId": baseline_id},
    headers={"Authorization": f"Bearer {token}"},
).json()["rules"]

if os_version:
    rules = [r for r in rules if os_version in (o["osVersion"] for o in r["supportedOs"])]
    label = f"macOS {os_version}"
else:
    label = "all macOS"

if odv_only:
    rules = [r for r in rules if r.get("odv")]

rules.sort(key=lambda r: (r["sectionName"], r["id"]))

if odv_only:
    print(f"Baseline: {baseline_id}  |  {label}  |  {len(rules)} rules with ODV (Organizational Defined Values)\n")
    rows = [
        (
            r["sectionName"],
            r["id"],
            r["odv"]["type"],
            str(r["odv"]["value"]),
            r["odv"]["hint"] if len(r["odv"]["hint"]) <= 40 else r["odv"]["hint"][:39] + "…",
        )
        for r in rules
    ]
    headers = ("SECTION", "RULE_ID", "TYPE", "VALUE", "HINT")
else:
    print(f"Baseline: {baseline_id}  |  {label}  |  {len(rules)} rules\n")
    rows = [
        (
            r["sectionName"],
            r["id"],
            r["title"] if len(r["title"]) <= 50 else r["title"][:49] + "…",
        )
        for r in rules
    ]
    headers = ("SECTION", "RULE_ID", "TITLE")

widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)] if rows else [len(h) for h in headers]
fmt = "  ".join(f"{{:<{w}}}" for w in widths)
print(fmt.format(*headers))
for row in rows:
    print(fmt.format(*row))

import os, sys, requests
from dotenv import load_dotenv

load_dotenv()
region = os.getenv("JAMF_REGION")
tenant_id = os.getenv("JAMF_TENANT_ID")
benchmark_id = sys.argv[1]

token = requests.post(
    f"https://{region}.apigw.jamf.com/auth/token",
    data={
        "grant_type": "client_credentials",
        "client_id": os.getenv("JAMF_CLIENT_ID"),
        "client_secret": os.getenv("JAMF_CLIENT_SECRET"),
    },
).json()["access_token"]

b = requests.get(
    f"https://{region}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/{tenant_id}/benchmarks/{benchmark_id}",
    headers={"Authorization": f"Bearer {token}"},
).json()

rules = b["rules"]
disabled = sorted(
    (r for r in rules if not r["enabled"]),
    key=lambda r: (r["sectionName"], r["id"]),
)

print(f"Disabled rules: {len(disabled)} of {len(rules)} total\n")
rows = [
    (
        r["sectionName"],
        r["id"],
        r["title"] if len(r["title"]) <= 50 else r["title"][:49] + "…",
    )
    for r in disabled
]
headers = ("SECTION", "RULE_ID", "TITLE")
widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)] if rows else [len(h) for h in headers]
fmt = "  ".join(f"{{:<{w}}}" for w in widths)
print(fmt.format(*headers))
for row in rows:
    print(fmt.format(*row))

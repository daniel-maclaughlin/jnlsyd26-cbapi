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

odv_rules = sorted(
    (r for r in b["rules"] if r.get("odv")),
    key=lambda r: (r["sectionName"], r["id"]),
)

print(f"Rules with ODV (Organizational Defined Values): {len(odv_rules)}\n")
rows = [
    (
        r["sectionName"],
        r["id"],
        r["odv"]["type"],
        str(r["odv"]["value"]),
        r["odv"]["hint"] if len(r["odv"]["hint"]) <= 40 else r["odv"]["hint"][:39] + "…",
    )
    for r in odv_rules
]
headers = ("SECTION", "RULE_ID", "TYPE", "VALUE", "HINT")
widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)]
fmt = "  ".join(f"{{:<{w}}}" for w in widths)
print(fmt.format(*headers))
for row in rows:
    print(fmt.format(*row))

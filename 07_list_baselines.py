import os, requests
from dotenv import load_dotenv

load_dotenv()
region = os.getenv("JAMF_REGION")
tenant_id = os.getenv("JAMF_TENANT_ID")

token = requests.post(
    f"https://{region}.apigw.jamf.com/auth/token",
    data={
        "grant_type": "client_credentials",
        "client_id": os.getenv("JAMF_CLIENT_ID"),
        "client_secret": os.getenv("JAMF_CLIENT_SECRET"),
    },
).json()["access_token"]

baselines = requests.get(
    f"https://{region}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/{tenant_id}/baselines",
    headers={"Authorization": f"Bearer {token}"},
).json()["baselines"]

print(f"Available baselines: {len(baselines)}\n")
rows = [
    (b["baselineId"], str(b["ruleCount"]), b["title"])
    for b in sorted(baselines, key=lambda b: b["title"])
]
headers = ("BASELINE_ID", "RULES", "TITLE")
widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)]
fmt = "  ".join(f"{{:<{w}}}" for w in widths)
print(fmt.format(*headers))
for row in rows:
    print(fmt.format(*row))

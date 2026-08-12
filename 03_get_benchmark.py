import os, sys, requests
from collections import Counter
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
sections = Counter(r["sectionName"] for r in rules)

print(f"Benchmark:    {b['title']}")
print(f"ID:           {b['benchmarkId']}")
print(f"Baseline:     {b['baselineId']}")
print(f"Enforcement:  {b['enforcementMode']}")
print(f"Sync state:   {'update available' if b['updateAvailable'] else 'up to date'}")
print(f"macOS:        {', '.join(str(v['osVersion']) for v in b['selectedOsVersions'])}")
print(f"Device grps:  {len(b['target']['deviceGroups'])}")
print()
enabled = sum(1 for r in rules if r["enabled"])
with_odv = sum(1 for r in rules if r.get("odv"))
print(f"Rules:        {len(rules)} total  |  {enabled} enabled  |  {with_odv} with ODV (Organizational Defined Values)")
print("By section:")
for name, count in sections.most_common():
    print(f"  {name}  ({count})")

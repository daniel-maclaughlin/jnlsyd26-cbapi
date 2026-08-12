import os, sys, json, requests
from dotenv import load_dotenv

load_dotenv()
region = os.getenv("JAMF_REGION")
tenant_id = os.getenv("JAMF_TENANT_ID")
title = sys.argv[1] if len(sys.argv) > 1 else "JNL Demo Benchmark"
enforcement = sys.argv[2] if len(sys.argv) > 2 else "MONITOR"  # MONITOR | MONITOR_AND_ENFORCE
os_version = int(sys.argv[3]) if len(sys.argv) > 3 else 26      # target macOS major version
baseline = "cis_lvl2"
group = "2c4c6124-868c-41de-b93c-4d0dc3c14aa3"
branch = {26: "tahoe", 15: "sequoia", 14: "sonoma", 13: "ventura"}[os_version]

overrides = json.load(open("overrides.json"))   # rule customisations: see overrides.json
odv = overrides.get("odv", {})
disable = set(overrides.get("disable", []))

token = requests.post(
    f"https://{region}.apigw.jamf.com/auth/token",
    data={
        "grant_type": "client_credentials",
        "client_id": os.getenv("JAMF_CLIENT_ID"),
        "client_secret": os.getenv("JAMF_CLIENT_SECRET"),
    },
).json()["access_token"]

data = requests.get(
    f"https://{region}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/{tenant_id}/rules",
    params={"baselineId": baseline},
    headers={"Authorization": f"Bearer {token}"},
).json()

def build(r):
    rule = {"id": r["id"], "enabled": False if r["id"] in disable else r["enabled"]}
    if r["id"] in odv:
        rule["odv"] = {"value": odv[r["id"]]}
    return rule

payload = {
    "title": title,
    "description": "Created via Jamf Platform API demo",
    "sourceBaselineId": baseline,
    "sources": [s for s in data["sources"] if s["branch"] == branch],
    "rules": [
        build(r) for r in data["rules"]
        if os_version in (o["osVersion"] for o in r["supportedOs"])
    ],
    "target": {"deviceGroups": [group]},
    "enforcementMode": enforcement,
}

resp = requests.post(
    f"https://{region}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/{tenant_id}/benchmarks",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    json=payload,
).json()

print(f"benchmarkId:     {resp.get('benchmarkId')}")
print(f"title:           {resp.get('title')}")
print(f"enforcementMode: {resp.get('enforcementMode')}")
print(f"baselineId:      {resp.get('baselineId')}")
print(f"deviceGroups:    {resp.get('target', {}).get('deviceGroups')}")

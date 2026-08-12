import os, sys, requests
from dotenv import load_dotenv

load_dotenv()
region = os.getenv("JAMF_REGION")
tenant_id = os.getenv("JAMF_TENANT_ID")
name_filter = sys.argv[1] if len(sys.argv) > 1 else None

token = requests.post(
    f"https://{region}.apigw.jamf.com/auth/token",
    data={
        "grant_type": "client_credentials",
        "client_id": os.getenv("JAMF_CLIENT_ID"),
        "client_secret": os.getenv("JAMF_CLIENT_SECRET"),
    },
).json()["access_token"]

url = f"https://{region}.apigw.jamf.com/api/device-groups/v1/tenant/{tenant_id}/device-groups"
groups, page = [], 0
while True:
    resp = requests.get(
        url, params={"page": page, "pageSize": 100},
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    groups += resp["results"]
    if not resp["hasNext"]:
        break
    page += 1

if name_filter:
    groups = [g for g in groups if name_filter.lower() in g["name"].lower()]

groups.sort(key=lambda g: g["name"])
suffix = f' matching "{name_filter}"' if name_filter else ""
print(f"Device groups: {len(groups)}{suffix}\n")
rows = [
    (
        g["id"],
        g["groupType"],
        g["deviceType"],
        str(g["memberCount"]),
        g["name"] if len(g["name"]) <= 40 else g["name"][:39] + "…",
    )
    for g in groups
]
headers = ("GROUP_ID", "TYPE", "DEVICE", "MEMBERS", "NAME")
widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)] if rows else [len(h) for h in headers]
fmt = "  ".join(f"{{:<{w}}}" for w in widths)
print(fmt.format(*headers))
for row in rows:
    print(fmt.format(*row))

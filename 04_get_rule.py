import os, sys, requests
from dotenv import load_dotenv

load_dotenv()
region = os.getenv("JAMF_REGION")
tenant_id = os.getenv("JAMF_TENANT_ID")
benchmark_id = sys.argv[1]
rule_id = sys.argv[2] if len(sys.argv) > 2 else None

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

if rule_id:
    rule = next((r for r in rules if r["id"] == rule_id), None)
    if not rule:
        print(f"Rule '{rule_id}' not found in benchmark.")
        sys.exit(1)
    odv = rule.get("odv")
    print(f"Rule:         {rule['id']}")
    print(f"Title:        {rule['title']}")
    print(f"Section:      {rule['sectionName']}")
    print(f"Enabled:      {rule['enabled']}")
    print(f"Reportable:   {rule['reportable']}")
    print(f"References:   {', '.join(rule['references'])}")
    print(f"Supported OS: {', '.join(str(o['osVersion']) for o in rule['supportedOs'])}")
    print(f"ODV:          {odv['value'] + '  (' + odv['hint'] + ')' if odv else 'none'}")
    print()
    print(rule["description"].strip())
else:
    print(f"Rules: {len(rules)} total\n")
    rows = [
        (
            r["sectionName"],
            r["id"],
            r["title"] if len(r["title"]) <= 42 else r["title"][:41] + "…",
            "yes" if r.get("odv") else "-",
        )
        for r in sorted(rules, key=lambda r: (r["sectionName"], r["id"]))
    ]
    headers = ("SECTION", "RULE_ID", "TITLE", "ODV")
    widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    for row in rows:
        print(fmt.format(*row))

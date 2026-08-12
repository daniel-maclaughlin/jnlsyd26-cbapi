import os, sys, json, requests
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

resp = requests.get(
    f"https://{region}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/{tenant_id}/benchmarks/{benchmark_id}",
    headers={"Authorization": f"Bearer {token}"},
)

print(json.dumps(resp.json(), indent=2))

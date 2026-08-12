import os, json, requests
from dotenv import load_dotenv

load_dotenv()
region = os.getenv("JAMF_REGION")

resp = requests.post(
    f"https://{region}.apigw.jamf.com/auth/token",
    data={
        "grant_type": "client_credentials",
        "client_id": os.getenv("JAMF_CLIENT_ID"),
        "client_secret": os.getenv("JAMF_CLIENT_SECRET"),
    },
)

print(json.dumps(resp.json(), indent=2))

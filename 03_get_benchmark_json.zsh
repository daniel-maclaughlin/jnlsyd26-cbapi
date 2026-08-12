#!/bin/zsh
source .env
BENCHMARK_ID=$1

TOKEN=$(curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=${JAMF_CLIENT_ID}" \
  -d "client_secret=${JAMF_CLIENT_SECRET}" | jq -r .access_token)

curl -s "https://${JAMF_REGION}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/${JAMF_TENANT_ID}/benchmarks/${BENCHMARK_ID}" \
  -H "Authorization: Bearer ${TOKEN}" | jq

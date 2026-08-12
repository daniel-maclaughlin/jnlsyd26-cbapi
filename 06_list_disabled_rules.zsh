#!/bin/zsh
source .env
BENCHMARK_ID=$1

TOKEN=$(curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=${JAMF_CLIENT_ID}" \
  -d "client_secret=${JAMF_CLIENT_SECRET}" | jq -r .access_token)

RESPONSE=$(curl -s "https://${JAMF_REGION}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/${JAMF_TENANT_ID}/benchmarks/${BENCHMARK_ID}" \
  -H "Authorization: Bearer ${TOKEN}")

print -- "Disabled rules: $(print -r -- "$RESPONSE" | jq '[.rules[]|select(.enabled|not)]|length') of $(print -r -- "$RESPONSE" | jq '.rules|length') total\n"
{
  print -- "SECTION\tRULE_ID\tTITLE"
  print -r -- "$RESPONSE" | jq -r '
    [.rules[] | select(.enabled|not)]
    | sort_by(.sectionName, .id)[]
    | [ .sectionName,
        .id,
        (.title | if length > 50 then .[0:49] + "…" else . end)
      ] | @tsv'
} | column -t -s $'\t'

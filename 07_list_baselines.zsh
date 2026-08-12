#!/bin/zsh
source .env

TOKEN=$(curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=${JAMF_CLIENT_ID}" \
  -d "client_secret=${JAMF_CLIENT_SECRET}" | jq -r .access_token)

RESPONSE=$(curl -s "https://${JAMF_REGION}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/${JAMF_TENANT_ID}/baselines" \
  -H "Authorization: Bearer ${TOKEN}")

print -- "Available baselines: $(print -r -- "$RESPONSE" | jq '.baselines|length')\n"
{
  print -- "BASELINE_ID\tRULES\tTITLE"
  print -r -- "$RESPONSE" | jq -r '
    .baselines
    | sort_by(.title)[]
    | [ .baselineId,
        .ruleCount,
        .title
      ] | @tsv'
} | column -t -s $'\t'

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

print -- "Rules with ODV (Organizational Defined Values): $(print -r -- "$RESPONSE" | jq '[.rules[]|select(.odv)]|length')\n"
{
  print -- "SECTION\tRULE_ID\tTYPE\tVALUE\tHINT"
  print -r -- "$RESPONSE" | jq -r '
    [.rules[] | select(.odv)]
    | sort_by(.sectionName, .id)[]
    | [ .sectionName,
        .id,
        .odv.type,
        .odv.value,
        (.odv.hint | if length > 40 then .[0:39] + "…" else . end)
      ] | @tsv'
} | column -t -s $'\t'

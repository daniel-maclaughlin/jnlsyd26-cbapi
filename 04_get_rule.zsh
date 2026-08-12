#!/bin/zsh
source .env
BENCHMARK_ID=$1
RULE_ID=$2

TOKEN=$(curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=${JAMF_CLIENT_ID}" \
  -d "client_secret=${JAMF_CLIENT_SECRET}" | jq -r .access_token)

RESPONSE=$(curl -s "https://${JAMF_REGION}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/${JAMF_TENANT_ID}/benchmarks/${BENCHMARK_ID}" \
  -H "Authorization: Bearer ${TOKEN}")

if [[ -n "$RULE_ID" ]]; then
  # Single rule detail
  print -r -- "$RESPONSE" | jq --arg id "$RULE_ID" '
    .rules[] | select(.id == $id) | {
      id, title, sectionName, enabled, reportable,
      references,
      supportedOs: [.supportedOs[].osVersion],
      odv: (if .odv then "\(.odv.value)  (\(.odv.hint))" else "none" end),
      description
    }'
else
  # List all rules as an aligned table
  print -- "Rules: $(print -r -- "$RESPONSE" | jq '.rules | length') total\n"
  {
    print -- "SECTION\tRULE_ID\tTITLE\tODV"
    print -r -- "$RESPONSE" | jq -r '
      .rules
      | sort_by(.sectionName, .id)[]
      | [ .sectionName,
          .id,
          (.title | if length > 42 then .[0:41] + "…" else . end),
          (if .odv then "yes" else "-" end)
        ] | @tsv'
  } | column -t -s $'\t'
fi

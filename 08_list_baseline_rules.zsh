#!/bin/zsh
source .env
BASELINE_ID=$1
OS_VERSION="" ODV=false
for arg in "${@:2}"; do
  [[ "$arg" == "odv" ]] && ODV=true || OS_VERSION=$arg
done

TOKEN=$(curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=${JAMF_CLIENT_ID}" \
  -d "client_secret=${JAMF_CLIENT_SECRET}" | jq -r .access_token)

RESPONSE=$(curl -s "https://${JAMF_REGION}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/${JAMF_TENANT_ID}/rules?baselineId=${BASELINE_ID}" \
  -H "Authorization: Bearer ${TOKEN}")

FILTER='.rules' LABEL="all macOS"
[[ -n "$OS_VERSION" ]] && { FILTER="[.rules[] | select([.supportedOs[].osVersion] | index(${OS_VERSION}))]"; LABEL="macOS ${OS_VERSION}"; }

if $ODV; then
  FILTER="[${FILTER}[] | select(.odv)]"
  print -- "Baseline: ${BASELINE_ID}  |  ${LABEL}  |  $(print -r -- "$RESPONSE" | jq "${FILTER} | length") rules with ODV (Organizational Defined Values)\n"
  { print -- "SECTION\tRULE_ID\tTYPE\tVALUE\tHINT"
    print -r -- "$RESPONSE" | jq -r "
      ${FILTER} | sort_by(.sectionName, .id)[]
      | [ .sectionName, .id, .odv.type, (.odv.value|tostring),
          (.odv.hint | if length > 40 then .[0:39] + \"…\" else . end) ] | @tsv"
  } | column -t -s $'\t'
else
  print -- "Baseline: ${BASELINE_ID}  |  ${LABEL}  |  $(print -r -- "$RESPONSE" | jq "${FILTER} | length") rules\n"
  { print -- "SECTION\tRULE_ID\tTITLE"
    print -r -- "$RESPONSE" | jq -r "
      ${FILTER} | sort_by(.sectionName, .id)[]
      | [ .sectionName, .id,
          (.title | if length > 50 then .[0:49] + \"…\" else . end) ] | @tsv"
  } | column -t -s $'\t'
fi

#!/bin/zsh
source .env
TITLE=${1:-"JNL Demo Benchmark"}
ENFORCEMENT=${2:-MONITOR}          # MONITOR | MONITOR_AND_ENFORCE
OS_VERSION=${3:-26}                # target macOS major version (26=tahoe,15=sequoia,14=sonoma,13=ventura)
BASELINE=cis_lvl2
GROUP=2c4c6124-868c-41de-b93c-4d0dc3c14aa3
OVERRIDES=$(cat overrides.json)    # rule customisations: see overrides.json
typeset -A BRANCH=(26 tahoe 15 sequoia 14 sonoma 13 ventura)

TOKEN=$(curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=${JAMF_CLIENT_ID}" \
  -d "client_secret=${JAMF_CLIENT_SECRET}" | jq -r .access_token)

RULES=$(curl -s "https://${JAMF_REGION}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/${JAMF_TENANT_ID}/rules?baselineId=${BASELINE}" \
  -H "Authorization: Bearer ${TOKEN}")

PAYLOAD=$(print -r -- "$RULES" | jq \
  --arg title "$TITLE" --arg baseline "$BASELINE" --arg group "$GROUP" \
  --arg mode "$ENFORCEMENT" --argjson os "$OS_VERSION" --arg branch "$BRANCH[$OS_VERSION]" \
  --argjson ov "$OVERRIDES" '{
    title: $title,
    description: "Created via Jamf Platform API demo",
    sourceBaselineId: $baseline,
    sources: [ .sources[] | select(.branch == $branch) ],
    rules: [ .rules[]
      | select([.supportedOs[].osVersion] | index($os))
      | {
          id,
          enabled: (if (.id | IN($ov.disable[])) then false else .enabled end)
        } + (if $ov.odv[.id] then {odv:{value:$ov.odv[.id]}} else {} end) ],
    target: { deviceGroups: [$group] },
    enforcementMode: $mode
  }')

curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/${JAMF_TENANT_ID}/benchmarks" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d "$PAYLOAD" | jq '{benchmarkId, title, enforcementMode, baselineId, deviceGroups: .target.deviceGroups}'

#!/bin/zsh
source .env
FILTER=$1

TOKEN=$(curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=${JAMF_CLIENT_ID}" \
  -d "client_secret=${JAMF_CLIENT_SECRET}" | jq -r .access_token)

URL="https://${JAMF_REGION}.apigw.jamf.com/api/device-groups/v1/tenant/${JAMF_TENANT_ID}/device-groups"
GROUPS="[]" PAGE=0
while :; do
  RESP=$(curl -s "${URL}?page=${PAGE}&pageSize=100" -H "Authorization: Bearer ${TOKEN}")
  GROUPS=$(jq -n --argjson a "$GROUPS" --argjson b "$(print -r -- "$RESP" | jq '.results')" '$a + $b')
  [[ "$(print -r -- "$RESP" | jq '.hasNext')" == "true" ]] || break
  ((PAGE++))
done

[[ -n "$FILTER" ]] && GROUPS=$(print -r -- "$GROUPS" | jq --arg f "$FILTER" '[.[] | select(.name | ascii_downcase | contains($f | ascii_downcase))]')

print -- "Device groups: $(print -r -- "$GROUPS" | jq 'length')${FILTER:+ matching \"$FILTER\"}\n"
{
  print -- "GROUP_ID\tTYPE\tDEVICE\tMEMBERS\tNAME"
  print -r -- "$GROUPS" | jq -r '
    sort_by(.name)[]
    | [ .id, .groupType, .deviceType, (.memberCount|tostring),
        (.name | if length > 40 then .[0:39] + "…" else . end) ] | @tsv'
} | column -t -s $'\t'

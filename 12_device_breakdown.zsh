#!/bin/zsh
source .env
BID=${1:-6a7968b7c2cc4289e9a67e97}
BASE="https://${JAMF_REGION}.apigw.jamf.com/api/compliance-benchmarks/v1/tenant/${JAMF_TENANT_ID}/benchmarks/${BID}"

TOKEN=$(curl -s -X POST "https://${JAMF_REGION}.apigw.jamf.com/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials" \
  -d "client_id=${JAMF_CLIENT_ID}" \
  -d "client_secret=${JAMF_CLIENT_SECRET}" | jq -r .access_token)

META=$(curl -s "$BASE" -H "Authorization: Bearer ${TOKEN}")
RULES=$(curl -s "$BASE/rules?page-size=500" -H "Authorization: Bearer ${TOKEN}")

print -- "\n\e[1m$(print -r -- "$META" | jq -r .title)\e[0m  \e[90mfailed-rule breakdown per device · baseline $(print -r -- "$META" | jq -r .baselineId)\e[0m"

# for every failing rule pull FAILED devices -> deviceId \t deviceName \t §ruleNumber \t ruleTitle
ROWS=$(print -r -- "$RULES" | jq -r '.results[] | select(.failed>0) | "\(.ruleId)\t\(.ruleNumber)\t\(.ruleTitle)"' | while IFS=$'\t' read -r rid rnum rtitle; do
  curl -s "$BASE/devices?rule-id=${rid}&rule-result=FAILED&page-size=500" -H "Authorization: Bearer ${TOKEN}" \
    | jq -r --arg n "$rnum" --arg t "$rtitle" '.results[] | [.deviceId, (.deviceName // .deviceId), $n, $t] | @tsv'
done)

print -- "\n\e[1mSummary\e[0m"
{
  print -- "DEVICE\tID\tFAILED"
  print -r -- "$ROWS" | awk -F'\t' '{n[$1]=$2; c[$1]++} END{for(k in c) print n[k]"\t"substr(k,1,8)"…\t"c[k]}' | sort -t$'\t' -k3 -rn
} | column -t -s $'\t'

# iterate unique device IDs, worst first
print -r -- "$ROWS" | awk -F'\t' '{c[$1]++} END{for(k in c) print c[k]"\t"k}' | sort -rn | cut -f2 | while read -r did; do
  dname=$(print -r -- "$ROWS" | awk -F'\t' -v d="$did" '$1==d{print $2; exit}')
  cnt=$(print -r -- "$ROWS" | awk -F'\t' -v d="$did" '$1==d{c++} END{print c}')
  print -- "\n\e[1;31m$dname\e[0m  \e[90m$did ($cnt failed)\e[0m"
  {
    print -- "§\tFAILED RULE"
    print -r -- "$ROWS" | awk -F'\t' -v d="$did" '$1==d{print $3"\t"$4}' \
      | sort -t. -k1,1n -k2,2n -k3,3n -k4,4n
  } | column -t -s $'\t'
done

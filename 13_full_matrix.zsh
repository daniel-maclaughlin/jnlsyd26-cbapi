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
RULES=$(curl -s "$BASE/rules?page-size=500&sort=ruleNumber" -H "Authorization: Bearer ${TOKEN}")

# per rule: deviceId \t deviceName \t state
STATES=$(print -r -- "$RULES" | jq -r '.results[] | "\(.ruleId)\t\(.ruleNumber)\t\(.ruleTitle)"' | while IFS=$'\t' read -r rid rnum rtitle; do
  curl -s "$BASE/devices?rule-id=${rid}&page-size=500" -H "Authorization: Bearer ${TOKEN}" \
    | jq -r --arg r "$rid" '.results[] | [$r, .deviceId, (.deviceName // .deviceId), .state] | @tsv'
done)

# ordered unique device ids (by name) and glyph map
DEVS=$(print -r -- "$STATES" | awk -F'\t' '{n[$2]=$3} END{for(k in n) print n[k]"\t"k}' | sort | cut -f2)
glyph() { case $1 in PASSED) print -n $'\e[32m✔\e[0m';; FAILED) print -n $'\e[31m✗\e[0m';; UNKNOWN) print -n $'\e[33m?\e[0m';; *) print -n $'\e[90m·\e[0m';; esac }

print -- "\n\e[1m$(print -r -- "$META" | jq -r .title)\e[0m  \e[90mfull pass/fail matrix · baseline $(print -r -- "$META" | jq -r .baselineId) · $(print -r -- "$META" | jq -r .enforcementMode)\e[0m\n"

# header row
HDR="§\tRULE"
for d in ${(f)DEVS}; do
  dn=$(print -r -- "$STATES" | awk -F'\t' -v d="$d" '$2==d{print $3; exit}')
  HDR="$HDR\t${dn:0:12}"
done

{
  print -- "$HDR"
  print -r -- "$RULES" | jq -r '.results[] | "\(.ruleId)\t\(.ruleNumber)\t\(.ruleTitle[0:44])"' | while IFS=$'\t' read -r rid rnum rtitle; do
    LINE="$rnum\t$rtitle"
    for d in ${(f)DEVS}; do
      st=$(print -r -- "$STATES" | awk -F'\t' -v r="$rid" -v d="$d" '$1==r && $2==d{print $4; exit}')
      LINE="$LINE\t$(glyph "$st")"
    done
    print -- "$LINE"
  done
} | column -t -s $'\t'

# totals
print -- ""
TLINE="\t\e[1mTotals\e[0m"
for d in ${(f)DEVS}; do
  p=$(print -r -- "$STATES" | awk -F'\t' -v d="$d" '$2==d && $4=="PASSED"{c++} END{print c+0}')
  f=$(print -r -- "$STATES" | awk -F'\t' -v d="$d" '$2==d && $4=="FAILED"{c++} END{print c+0}')
  u=$(print -r -- "$STATES" | awk -F'\t' -v d="$d" '$2==d && $4=="UNKNOWN"{c++} END{print c+0}')
  TLINE="$TLINE\t\e[32m${p}✔\e[0m \e[31m${f}✗\e[0m \e[33m${u}?\e[0m"
done
print -- "$TLINE" | column -t -s $'\t'
print -- "\n\e[90m✔ passed   ✗ failed   ? unknown   · no data\e[0m"

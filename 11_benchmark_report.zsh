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
PCT=$(curl -s "$BASE/compliance-percentage" -H "Authorization: Bearer ${TOKEN}" | jq '.compliancePercentage')
RULES=$(curl -s "$BASE/rules?page-size=500&sort=failed:desc" -H "Authorization: Bearer ${TOKEN}")

# color a bar: $1=percent $2=width -> filled/empty blocks, green>=80 yellow>=50 else red
bar() {
  local pct=$1 width=${2:-24} filled color
  filled=$(( (pct * width + 50) / 100 ))
  (( pct >= 80 )) && color=32 || { (( pct >= 50 )) && color=33 || color=31; }
  printf "\e[%sm%s\e[90m%s\e[0m" "$color" "$(printf '█%.0s' {1..$filled})" "$(printf '░%.0s' {1..$((width-filled))})"
}

TITLE=$(print -r -- "$META" | jq -r .title)
BASELINE=$(print -r -- "$META" | jq -r .baselineId)
MODE=$(print -r -- "$META" | jq -r .enforcementMode)
DEVICES=$(print -r -- "$RULES" | jq '[.results[].numberOfDevices] | max // 0')
TOTAL=$(print -r -- "$RULES" | jq '.totalCount')
PASSING=$(print -r -- "$RULES" | jq '[.results[] | select(.passPercentage==100)] | length')
FAILING=$(print -r -- "$RULES" | jq '[.results[] | select(.passPercentage==0)] | length')
PARTIAL=$(( TOTAL - PASSING - FAILING ))
PCTI=${PCT%.*}

print -- "\n\e[1m$TITLE\e[0m  \e[90mbaseline $BASELINE · $MODE · $BID\e[0m"
print -- "\nOverall  $(bar $PCTI 28)  \e[1m${PCTI}%\e[0m"
print -- "\e[90m$PASSING passing · $PARTIAL partial · $FAILING failing · $TOTAL rules across $DEVICES device(s)\e[0m\n"

print -- "\e[1mBy CIS section\e[0m"
print -r -- "$RULES" | jq -r '
  [ .results[] | { s: (.ruleNumber | split(".")[0]), p: .passed, t: (.passed + .failed) } ]
  | group_by(.s)[]
  | { s: .[0].s, p: (map(.p) | add), t: (map(.t) | add) }
  | "\(.s)\t\(if .t>0 then (.p*100/.t|floor) else 0 end)"' | while IFS=$'\t' read -r sec spct; do
  printf "  §%s  %s  %s%%\n" "$sec" "$(bar $spct 18)" "$spct"
done

print -- "\n\e[1mRules — worst first\e[0m"
{
  print -- "§\tRULE\tPASS\tRESULT"
  print -r -- "$RULES" | jq -r '.results[0:25][]
    | [ .ruleNumber,
        (.ruleTitle | if length > 46 then .[0:45] + "…" else . end),
        "\(.passPercentage|floor)%",
        "\(.passed)✓ \(.failed)✗\(if .unknown>0 then " \(.unknown)?" else "" end)" ] | @tsv'
} | column -t -s $'\t'
(( TOTAL > 25 )) && print -- "\e[90m… $((TOTAL-25)) more rules (sorted by failures)\e[0m"

set -e
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36"
curl -sL -A "$UA" https://gofile.io/js/wt.obf.js -o wt.js
T=$(curl -s -X POST https://api.gofile.io/accounts | jq -r .data.token)
WT=$(node gofile/wt_run.js "$T")
curl -s -A "$UA" "https://api.gofile.io/contents/$1?cache=true" -H "Authorization: Bearer $T" -H "X-Website-Token: $WT" -H "X-BL: en-US" > c.json
jq -c '.status' c.json
mkdir -p dl
jq -r '.data.children|to_entries[]|"\(.value.name)\t\(.value.link)"' c.json | while IFS=$'\t' read n l; do
  curl -sL -A "$UA" -H "Cookie: accountToken=$T" -o "dl/$n" "$l"; ls -la "dl/$n"; done

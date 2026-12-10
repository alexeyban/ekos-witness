#!/usr/bin/env bash
# The smallest complete demo: a title card, two real commands, a recap — recorded, narrated, built.
#   ./record.sh [DEMO_DIR]          (default ./demo)   then:  DEMO=demo witness build --name hello-cli
# Narrations are in narration/; every number they say is printed by the command of the same step.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; WITNESS="$HERE/../../bin/witness"
export DEMO="${1:-$HERE/demo}" DEMO_PROMPT_USER="${DEMO_PROMPT_USER:-dev@demo}" DEMO_PROMPT_CWD="~/hello"
"$WITNESS" new "$DEMO" >/dev/null
step() { mkdir -p "$DEMO/steps/$1"; echo "$2" > "$DEMO/steps/$1/title.txt"; cp "$HERE/narration/$1.txt" "$DEMO/steps/$1/narration.txt"; }

step 00-title "Hello, narrated demo"
cat > "$DEMO/steps/00-title/card.html" <<'HTML'
<div class="card"><h1>Hello, <span class="a">narrated demo</span></h1>
<p class="sub">Two real commands, their real output, a synthetic voice.</p>
<p class="row"><span class="k">1</span> &nbsp;Sort a small CSV</p>
<p class="row"><span class="k">2</span> &nbsp;A sum we can check</p>
<p class="foot">Made with EKOS Witness</p></div>
HTML
"$WITNESS" term-shot --card "$DEMO/steps/00-title/card.html" --card-out "$DEMO/steps/00-title/shot-1.png" >/dev/null
echo shot-1.png > "$DEMO/steps/00-title/shots.txt"

step 01-table "Sort a small CSV"
cd "$DEMO"
printf 'Novi Sad,368967\nBelgrade,1197714\nNis,249501\n' > cities.csv
"$WITNESS" run steps/01-table output.txt "sort -t, -k2 -nr cities.csv" >/dev/null
"$WITNESS" term-shot steps/01-table/output.txt "sort -t, -k2 -nr cities.csv" steps/01-table/shot --hl 1 >/dev/null
ls steps/01-table/shot-*.png | xargs -n1 basename > steps/01-table/shots.txt

step 02-sum "A sum we can check"
"$WITNESS" run steps/02-sum output.txt "python3 -c 'print(sum(range(1, 101)))'" >/dev/null
"$WITNESS" term-shot steps/02-sum/output.txt "python3 -c 'print(sum(range(1, 101)))'" steps/02-sum/shot --hl 1 >/dev/null
ls steps/02-sum/shot-*.png | xargs -n1 basename > steps/02-sum/shots.txt

for s in steps/*/; do "$WITNESS" narrate "$s"; done
"$WITNESS" review
echo "review: $DEMO/review.html   next: DEMO=$DEMO $WITNESS build --name hello-cli"

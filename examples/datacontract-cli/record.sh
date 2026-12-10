#!/usr/bin/env bash
# Proof of concept: record the datacontract-cli demo (see RUNBOOK.md) with EKOS Witness.
#
#   ./record.sh [DEMO_DIR]            capture every step: commands, outputs, shots, cards, facts
#   then: write/adjust narration (RUNBOOK.md §4), `witness narrate` each step, `witness review`, `witness build`
#
# Everything shown is run here, now, in DEMO_DIR/work. The datacontract-cli version is pinned (DC_VERSION).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WITNESS="$HERE/../../bin/witness"
export DEMO="$(mkdir -p "${1:-$HERE/demo}" && cd "${1:-$HERE/demo}" && pwd)"
export BRAND="${BRAND:-default}" DEMO_TITLE="Data contracts, tested on real data"
export DEMO_PROMPT_USER="${DEMO_PROMPT_USER:-dev@demo}" DEMO_PROMPT_CWD="~/orders-contract"
export COLUMNS=128
DC_VERSION="${DC_VERSION:-1.2.12}"
# shellcheck source=/dev/null
[ -f "$HERE/../../config.env" ] && . "$HERE/../../config.env"
WITNESS_HOME="${WITNESS_HOME:-$HOME/.local/share/ekos-witness}"

# --- the product under demo, in its own venv (Python 3.10–3.12) ---------------------------------
DCV="$WITNESS_HOME/venv-datacontract-$DC_VERSION"
if [ ! -x "$DCV/bin/datacontract" ]; then
  PYV=$(for p in python3.12 python3.11 python3.10; do command -v $p && break; done)
  [ -n "$PYV" ] || { echo "need python3.10–3.12 for datacontract-cli" >&2; exit 1; }
  "$PYV" -m venv "$DCV" && "$DCV/bin/pip" install -q "datacontract-cli[duckdb]==$DC_VERSION"
fi
# Witness's own Python (playwright) must be fixed before the product's venv goes first on PATH
WITNESS_PY="${WITNESS_PY:-$WITNESS_HOME/venv/bin/python}"; [ -x "$WITNESS_PY" ] || WITNESS_PY="$(command -v python3)"
export WITNESS_PY="$(command -v "$WITNESS_PY")"
export PATH="$DCV/bin:$PATH"        # so the commands read exactly as a user would type them

"$WITNESS" new "$DEMO" >/dev/null
mkdir -p "$DEMO/brand" && cp "$HERE/brand/"* "$DEMO/brand/"
WORK="$DEMO/work"; rm -rf "$WORK"; mkdir -p "$WORK"
cp "$HERE/data/"*.py "$WORK/"
cd "$WORK"
log() { printf '%s  %s\n' "$(date -Is)" "$*" >> "$DEMO/RUNLOG.md"; }
log "record.sh start; datacontract-cli $DC_VERSION; $(python3 -V); $(uname -sr)"

step() {   # step ID "Title"
  S="$DEMO/steps/$1"; rm -rf "$S"; mkdir -p "$S"; echo "$2" > "$S/title.txt"; : > "$S/shots.txt"; N=0
  [ -f "$HERE/narration/$1.txt" ] && cp "$HERE/narration/$1.txt" "$S/narration.txt"; true
}
quiet() {  # run a setup command that is recorded in cmd.sh but not shown
  Q=$((${Q:-0} + 1)); "$WITNESS" run "$S" "output-setup-$Q.txt" "$1" >/dev/null || true
}
cap() {    # cap 'command' [term-shot options] — run it, keep its output, render its shots
  local cmd="$1"; shift; N=$((N + 1))
  "$WITNESS" run "$S" "output-$N.txt" "$cmd" >/dev/null || true        # failures are content here
  if [ -n "${BREAK_AT:-}" ]; then   # start a new frame at the line matching $BREAK_AT (e.g. a summary)
    set -- "$@" --break "$(grep -n "$BREAK_AT" "$S/output-$N.txt" | head -1 | cut -d: -f1)"; fi
  "$WITNESS" term-shot "$S/output-$N.txt" "$cmd" "$S/shot-$N" "$@" | xargs -n1 basename >> "$S/shots.txt"
}
card() {   # card ID FILE — rendered from its copy in the step, so the evidence holds no path outside $DEMO
  cp "$2" "$S/card.html"
  "$WITNESS" term-shot --card "$S/card.html" --card-out "$S/shot-1.png" >/dev/null; echo shot-1.png > "$S/shots.txt"
}
weigh() {  # weigh W1 W2 … — time weights for the step's shots, in shots.txt order (presentation only)
  [ "$(wc -l < "$S/shots.txt")" -eq $# ] || { echo "weigh: $# weights for $(wc -l < "$S/shots.txt") shots in $S" >&2; return; }
  paste -d' ' "$S/shots.txt" <(printf '%s\n' "$@") > "$S/shots.tmp" && mv "$S/shots.tmp" "$S/shots.txt"
}

step 00-title "Data contracts, tested on real data"
card 00-title "$HERE/cards/title.html"

step 01-data "The data and the tool"
python3 make_data.py orders.csv
cap "datacontract --version && head -6 orders.csv && wc -l orders.csv"

step 02-import "Import a contract from the CSV"
cap "datacontract import csv --source orders.csv --no-examples --output datacontract.yaml --id orders --owner sales-analytics"
cap "cat datacontract.yaml"
weigh 0.4 1.3 1.3

step 03-tighten "Tighten it, then lint it"
quiet "cp datacontract.yaml datacontract.imported.yaml && python3 tighten.py datacontract.yaml"
cap "diff -u --color=always datacontract.imported.yaml datacontract.yaml"
cap "datacontract lint datacontract.yaml"
weigh 1.2 1.2 0.6

step 04-test "Test the contract against the data"
cap "datacontract test datacontract.yaml"

step 05-bad "A bad delivery"
cap "sed -n '/# BAD/,/does not allow/p' make_data.py"
quiet "python3 make_data.py orders.csv bad"
BREAK_AT="Data contract is invalid" cap "datacontract test datacontract.yaml"

step 06-breaking "A breaking change, before it ships"
quiet "python3 propose_v2.py datacontract.yaml datacontract-v2.yaml"
cap "diff -u --color=always datacontract.yaml datacontract-v2.yaml"
cap "datacontract breaking datacontract.yaml datacontract-v2.yaml 2>&1 | head -12"
weigh 1.5 0.4 1.4

step 07-export "Export to SQL and HTML"
cap "datacontract export sql datacontract.yaml --dialect postgres"
quiet "datacontract export html datacontract.yaml --output orders.html"
PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$WORK" >/dev/null 2>&1 & HTTPD=$!
trap 'kill $HTTPD 2>/dev/null || true' EXIT
for _ in $(seq 50); do curl -sf -o /dev/null "http://localhost:$PORT/orders.html" && break; sleep 0.1; done
"$WITNESS" web-shot "http://localhost:$PORT/orders.html" "$S/shot-2.png" >/dev/null && echo shot-2.png >> "$S/shots.txt"
"$WITNESS" web-shot "http://localhost:$PORT/orders.html" "$S/shot-3.png" --scroll-to "Schema" >/dev/null && echo shot-3.png >> "$S/shots.txt"
kill $HTTPD 2>/dev/null || true

# --- the recap card and a facts sheet, both built only from the captured outputs ------------------
step 08-recap "What we saw"
python3 - "$DEMO" "$HERE/cards/recap.template.html" "$S" <<'PY'
import re, sys, pathlib
demo, tpl, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]).read_text(), pathlib.Path(sys.argv[3])
strip = lambda s: re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", s)
read = lambda p: strip((demo / "steps" / p).read_text(errors="replace"))
ver = read("01-data/output-1.txt").split()[0]
rows = int(re.search(r"(\d+) orders\.csv", read("01-data/output-1.txt")).group(1)) - 1
passed = re.search(r"Ran (\d+) checks", read("04-test/output-1.txt")).group(1)
bad = read("05-bad/output-2.txt")
errors = re.findall(r"^\s*(\d+)\) (\w+) ", bad, re.M)
breaking = re.search(r"\[ (\d+) Error", read("06-breaking/output-2.txt")).group(1)
facts = {"VERSION": ver, "ROWS": rows, "PASSED": passed, "FAILED": len(errors),
         "FAILED_FIELDS": ", ".join(f for _, f in errors), "BREAKING": breaking}
html = tpl
for k, v in facts.items():
    html = html.replace("{{" + k + "}}", str(v))
(out / "card.html").write_text(html)
(demo / "FACTS.md").write_text("# Facts from this run (write narration from these and the outputs)\n\n" +
    "".join(f"- {k}: {v}\n" for k, v in facts.items()))
print(facts)
PY
"$WITNESS" term-shot --card "$S/card.html" --card-out "$S/shot-1.png" >/dev/null; echo shot-1.png > "$S/shots.txt"

log "record.sh done"
cat <<EOF

Captured: $DEMO/steps   facts: $DEMO/FACTS.md   run log: $DEMO/RUNLOG.md
Next (RUNBOOK.md §4–5):
  1. look at every shot; check each steps/*/narration.txt against its outputs and FACTS.md
  2. for s in $DEMO/steps/*/; do DEMO=$DEMO $WITNESS narrate \$s; done
  3. DEMO=$DEMO $WITNESS review      # evidence must show 0 warnings
  4. DEMO=$DEMO $WITNESS build --name datacontract-cli-demo
EOF

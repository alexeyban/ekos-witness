#!/usr/bin/env bash
# doctor.sh — check everything the scripts use; exit 1 if something required is missing.
#   ./doctor.sh            checks
#   ./doctor.sh --voice    also synthesize a test sentence and print the voice's words per minute
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
[ -f "$SKILL/config.env" ] && . "$SKILL/config.env"
WITNESS_HOME="${WITNESS_HOME:-$HOME/.local/share/ekos-witness}"
PY="${WITNESS_PY:-$WITNESS_HOME/venv/bin/python}"; [ -x "$PY" ] || PY=python3
KOKORO_PYTHON="${KOKORO_PYTHON:-$WITNESS_HOME/venv-kokoro/bin/python}"
WHISPER="${WHISPER:-$WITNESS_HOME/venv-anim/bin/whisper}"
bad=0
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
no()   { printf '  \033[31m✗\033[0m %s\n' "$*"; bad=1; }
opt()  { printf '  \033[33m–\033[0m %s\n' "$*"; }

echo "required"
for t in ffmpeg ffprobe python3 script; do command -v $t >/dev/null && ok "$t" || no "$t not found"; done
filters=$(ffmpeg -hide_banner -filters 2>/dev/null)
for f in zoompan xfade drawtext; do grep -q " $f " <<<"$filters" && ok "ffmpeg filter $f" || no "ffmpeg has no $f filter"; done
grep -q " subtitles " <<<"$filters" && ok "ffmpeg filter subtitles (libass)" || opt "no libass: --burn-subs won't work (soft subtitles still do)"
for f in "${WITNESS_FONT:-/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf}" "${WITNESS_FONT_BOLD:-/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf}"; do
  [ -f "$f" ] && ok "font $(basename "$f")" || no "font $f (set WITNESS_FONT / WITNESS_FONT_BOLD)"; done
fc-list 2>/dev/null | grep -qi "Ubuntu Mono" && ok "font Ubuntu Mono (narrow terminal fallback)" || opt "Ubuntu Mono missing: very wide output wraps sooner"
"$PY" -c "import playwright, ansi2html" 2>/dev/null && ok "playwright + ansi2html ($PY)" || no "playwright/ansi2html in $PY (run setup.sh)"
"$PY" - <<'EOF' 2>/dev/null && ok "chromium launches" || no "chromium does not launch (setup.sh --with-deps)"
from playwright.sync_api import sync_playwright
with sync_playwright() as p: p.chromium.launch().close()
EOF
python3 "$SKILL/scripts/brand.py" >/dev/null 2>&1 && ok "brand: ${BRAND:-default}$([ -d "${DEMO:-/nonexistent}/brand" ] && echo " + \$DEMO/brand")" || no "brand ${BRAND:-} does not load (python3 scripts/brand.py)"

echo "voice"
if [ -x "$KOKORO_PYTHON" ] && "$KOKORO_PYTHON" -c "import kokoro, soundfile" 2>/dev/null; then ok "Kokoro ($KOKORO_PYTHON)"
else opt "Kokoro not installed (setup.sh), or use \$VOICE=<piper voice> / \$TTS"; fi
command -v espeak-ng >/dev/null && ok "espeak-ng (Kokoro's fallback for unknown words)" || opt "espeak-ng missing: Kokoro may skip unknown words"
command -v piper >/dev/null && ok "piper" || opt "piper not installed (optional engine)"

echo "animation (optional)"
[ -x "$WHISPER" ] || WHISPER=$(command -v whisper || true)
[ -n "$WHISPER" ] && [ -x "$WHISPER" ] && ok "whisper ($WHISPER)" || opt "whisper missing (setup.sh --anim)"
command -v tesseract >/dev/null && ok "tesseract" || opt "tesseract missing (text boxes for screen scenes)"
grep -q "fonts.googleapis" "$SKILL/scripts/anim/lib/fonts.css" && opt "scene fonts load from Google Fonts at render time (setup.sh --offline-fonts)" || ok "scene fonts local"

if [ "${1:-}" = "--voice" ]; then
  echo "voice test"
  t=$(mktemp -d); echo "This is a test of the narration voice. It reads one short paragraph so we can measure how many words it speaks per minute, which decides how long each narration should be." > "$t/narration.txt"
  "$SKILL/scripts/narrate.sh" "$t" && echo "  sample: $t/narration.wav"
fi
[ $bad = 0 ] && echo "ready" || { echo "fix the ✗ items above"; exit 1; }

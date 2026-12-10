#!/usr/bin/env bash
# setup.sh — install what the scripts need into $WITNESS_HOME (default ~/.local/share/ekos-witness)
# and write config.env beside this file. Safe to re-run.
#
#   ./setup.sh                 screenshots + Kokoro TTS
#   ./setup.sh --anim          + Whisper (word times) for the animated cut
#   ./setup.sh --qwen          + Qwen3-TTS (slow on CPU; optional second voice engine)
#   ./setup.sh --offline-fonts download Nunito + JetBrains Mono (OFL) so scenes render without network
#   ./setup.sh --with-deps     also let Playwright install Chromium's system libraries (needs root/sudo)
#   ./setup.sh --no-tts        skip Kokoro (bring your own: $TTS / $VOICE=<piper voice>)
#
# System packages are not installed here; the script tells you what is missing:
#   Debian/Ubuntu: sudo apt install ffmpeg espeak-ng fonts-dejavu-core fonts-ubuntu python3-venv tesseract-ocr
set -euo pipefail
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WITNESS_HOME="${WITNESS_HOME:-$HOME/.local/share/ekos-witness}"
ANIM=0 QWEN=0 FONTS=0 DEPS=0 TTS=1
for a in "$@"; do case "$a" in
  --anim) ANIM=1 ;; --qwen) QWEN=1 ;; --offline-fonts) FONTS=1 ;; --with-deps) DEPS=1 ;; --no-tts) TTS=0 ;;
  --yes) ;; *) echo "unknown option $a" >&2; exit 2 ;; esac; done
# CPU wheels of torch (a few hundred MB instead of several GB of CUDA); unset to use the default index
TORCH_INDEX="${TORCH_INDEX-https://download.pytorch.org/whl/cpu}"

say() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
missing=()
for t in ffmpeg ffprobe python3 script; do command -v "$t" >/dev/null || missing+=("$t"); done
[ "$TTS" = 1 ] && { command -v espeak-ng >/dev/null || missing+=("espeak-ng"); }
fc-list : family 2>/dev/null | grep -i "DejaVu Sans" >/dev/null || missing+=("fonts-dejavu-core")   # not grep -q: SIGPIPE + pipefail
if [ ${#missing[@]} -gt 0 ]; then
  echo "missing system tools: ${missing[*]}" >&2
  echo "Debian/Ubuntu: sudo apt install ffmpeg espeak-ng fonts-dejavu-core fonts-ubuntu python3-venv util-linux libatomic1" >&2
  exit 1
fi
python3 -c 'import sys; assert (3, 10) <= sys.version_info[:2] <= (3, 12), sys.version' 2>/dev/null \
  || echo "warning: Kokoro and Whisper are tested on Python 3.10–3.12; you have $(python3 -V)" >&2

mkdir -p "$WITNESS_HOME"
venv() { [ -x "$WITNESS_HOME/$1/bin/python" ] || python3 -m venv "$WITNESS_HOME/$1"; "$WITNESS_HOME/$1/bin/pip" install -q --upgrade pip; }
torch_pip() { if [ -n "$TORCH_INDEX" ]; then "$WITNESS_HOME/$1/bin/pip" install -q torch --index-url "$TORCH_INDEX"; fi; }

say "screenshots: $WITNESS_HOME/venv (playwright, ansi2html, chromium)"
venv venv
"$WITNESS_HOME/venv/bin/pip" install -q playwright ansi2html
if [ "$DEPS" = 1 ]; then "$WITNESS_HOME/venv/bin/playwright" install --with-deps chromium
else "$WITNESS_HOME/venv/bin/playwright" install chromium; fi

if [ "$TTS" = 1 ]; then
  say "voice: $WITNESS_HOME/venv-kokoro (Kokoro-82M, Apache-2.0; weights from Hugging Face on first use)"
  venv venv-kokoro; torch_pip venv-kokoro
  "$WITNESS_HOME/venv-kokoro/bin/pip" install -q kokoro soundfile
fi
if [ "$QWEN" = 1 ]; then
  say "voice: $WITNESS_HOME/venv-qwen (Qwen3-TTS)"
  venv venv-qwen; torch_pip venv-qwen
  "$WITNESS_HOME/venv-qwen/bin/pip" install -q qwen-tts soundfile
fi
if [ "$ANIM" = 1 ]; then
  say "animation: $WITNESS_HOME/venv-anim (openai-whisper for word times)"
  venv venv-anim; torch_pip venv-anim
  "$WITNESS_HOME/venv-anim/bin/pip" install -q openai-whisper
  command -v tesseract >/dev/null || echo "note: tesseract-ocr not found (used to locate text on screenshots)" >&2
fi
if [ "$FONTS" = 1 ]; then
  say "fonts: Nunito + JetBrains Mono (SIL OFL) → scripts/anim/lib/fonts/"
  F="$SKILL/scripts/anim/lib/fonts"; mkdir -p "$F"; css=""
  for spec in nunito:600 nunito:700 nunito:800 nunito:900 jetbrains-mono:500 jetbrains-mono:700; do
    fam="${spec%%:*}" w="${spec##*:}"
    curl -fsSL "https://cdn.jsdelivr.net/fontsource/fonts/${fam}@latest/latin-${w}-normal.woff2" -o "$F/${fam}-${w}.woff2"
    name=$([ "$fam" = nunito ] && echo Nunito || echo "JetBrains Mono")
    css+="@font-face{font-family:'$name';font-weight:$w;font-display:block;src:url('fonts/${fam}-${w}.woff2') format('woff2')}"$'\n'
  done
  printf '%s' "$css" > "$SKILL/scripts/anim/lib/fonts.css"
fi

cat > "$SKILL/config.env" <<EOF
# written by setup.sh $(date -Is)
WITNESS_HOME="$WITNESS_HOME"
WITNESS_PY="$WITNESS_HOME/venv/bin/python"
KOKORO_PYTHON="$WITNESS_HOME/venv-kokoro/bin/python"
QWEN_TTS_PYTHON="$WITNESS_HOME/venv-qwen/bin/python"
WHISPER="$WITNESS_HOME/venv-anim/bin/whisper"
EOF
chmod +x "$SKILL/bin/witness" "$SKILL/doctor.sh" "$SKILL"/scripts/*.sh "$SKILL"/scripts/anim/timing/run.sh
say "done; config in $SKILL/config.env"
"$SKILL/doctor.sh" || true

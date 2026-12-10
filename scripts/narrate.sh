#!/usr/bin/env bash
# narrate.sh STEP_DIR — narration.txt -> narration.wav; prints the voice, word count, duration and the
# speaking rate, so the text can be resized to the target length (the voice sets the rate, not you).
#
# $VOICE picks the engine (default: brand.json "voice", else kokoro:am_michael; keep one voice per demo):
#   kokoro:<voice>        Kokoro-82M, tts/kokoro_tts.py (pronunciations: tts/pronunciations.json)
#   qwen3:<size>:<spk>    Qwen3-TTS CustomVoice, tts/qwen3_tts.py (slow on CPU: minutes per step)
#   <piper voice>         Piper, e.g. en_US-ryan-high, through the `piper` CLI
# Each engine runs in its own Python: $KOKORO_PYTHON, $QWEN_TTS_PYTHON (defaults below).
# $TTS (a script taking `TEXT -o OUT.wav -m VOICE`, run with $TTS_PYTHON) overrides the engine choice.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
[ -f "$HERE/../config.env" ] && . "$HERE/../config.env"          # written by setup.sh
WITNESS_HOME="${WITNESS_HOME:-$HOME/.local/share/ekos-witness}"
[ -n "${DEMO:-}" ] && export DEMO="$(cd "$DEMO" && pwd)"   # brand.py reads $DEMO/brand after the cd below
VOICE="${VOICE:-$(python3 -c "import sys; sys.path.insert(0, '$HERE'); import brand; print(brand.config().get('voice', 'kokoro:am_michael'))")}"
KOKORO_PYTHON="${KOKORO_PYTHON:-$WITNESS_HOME/venv-kokoro/bin/python}"
QWEN_TTS_PYTHON="${QWEN_TTS_PYTHON:-$WITNESS_HOME/venv-qwen/bin/python}"
cd "$1"
if [ -n "${TTS:-}" ]; then
  "${TTS_PYTHON:-python3}" "$TTS" narration.txt -o narration.wav -m "$VOICE" >/dev/null 2>&1
else
  case "$VOICE" in
    kokoro:*) "$KOKORO_PYTHON" "$HERE/tts/kokoro_tts.py" narration.txt -o narration.wav -m "$VOICE" >/dev/null 2>&1 ;;
    qwen3:*)  "$QWEN_TTS_PYTHON" "$HERE/tts/qwen3_tts.py" narration.txt -o narration.wav -m "$VOICE" >/dev/null 2>&1 ;;
    *)        piper -m "$VOICE" -f narration.wav < narration.txt >/dev/null 2>&1 ;;
  esac
fi
words=$(wc -w < narration.txt)
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 narration.wav)
echo "voice=$([ -n "${TTS:-}" ] && echo "custom:$TTS" || echo "$VOICE") words=$words duration=$dur wpm=$(python3 -c "print(round($words/$dur*60))")"

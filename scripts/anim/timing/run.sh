#!/bin/bash
# Word timestamps for every step's narration → anim/timing/<id>.json (run from $DEMO).
# CPU by default ($WHISPER_DEVICE=cuda to use a GPU); model $WHISPER_MODEL (default base.en).
# Whisper: $WHISPER (default: whisper on PATH, else $WITNESS_HOME/venv-anim/bin/whisper).
cd "${DEMO:-.}"
WITNESS_HOME="${WITNESS_HOME:-$HOME/.local/share/ekos-witness}"
WHISPER="${WHISPER:-$(command -v whisper || echo "$WITNESS_HOME/venv-anim/bin/whisper")}"
mkdir -p anim/timing
for d in steps/*/; do id=$(basename $d)
  [ -f anim/timing/$id.json ] && continue
  [ -d anim/timing/tmp_$id ] && continue
  "$WHISPER" "$d/narration.wav" --language en --word_timestamps True --output_format json \
    --output_dir anim/timing/tmp_$id --fp16 False --device "${WHISPER_DEVICE:-cpu}" --model "${WHISPER_MODEL:-base.en}" >/dev/null 2>&1
  mv anim/timing/tmp_$id/narration.json anim/timing/$id.json && rm -rf anim/timing/tmp_$id
  echo "done $id"
done

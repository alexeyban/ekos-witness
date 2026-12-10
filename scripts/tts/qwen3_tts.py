#!/usr/bin/env python3
"""Qwen3-TTS (CustomVoice) narration with narrate.sh's interface:

    qwen3_tts.py TEXT_FILE -o OUT.wav -m qwen3:<size>:<speaker>      e.g. qwen3:1.7B:Ryan, qwen3:0.6B:Ryan

Runs locally (weights from Hugging Face, cached); CPU by default (QWEN_TTS_DEVICE=cuda:0 on a GPU with room).
Env: QWEN_TTS_DEVICE (cuda:0 | cpu), QWEN_TTS_INSTRUCT (style instruction; 1.7B only),
QWEN_TTS_SEED (default 1234: the same text gives the same audio)."""
import argparse, os, re, sys, time
import numpy as np, soundfile as sf, torch
from qwen_tts import Qwen3TTSModel

ap = argparse.ArgumentParser()
ap.add_argument("text"); ap.add_argument("-o", "--output", required=True); ap.add_argument("-m", "--model", default="qwen3:1.7B:Ryan")
a = ap.parse_args()
_, size, speaker = a.model.split(":")
repo = f"Qwen/Qwen3-TTS-12Hz-{size}-CustomVoice"
text = open(a.text, encoding="utf-8").read().strip()
dev = os.environ.get("QWEN_TTS_DEVICE", "cpu")   # a 4 GB GPU holds neither model next to other work
dtype = torch.float16 if dev.startswith("cuda") else torch.float32
torch.manual_seed(int(os.environ.get("QWEN_TTS_SEED", "1234")))
t0 = time.time()
m = Qwen3TTSModel.from_pretrained(repo, device_map=dev, dtype=dtype, attn_implementation="sdpa")
t1 = time.time()
# one sentence group per call keeps long narrations stable; pieces are joined with a short pause
parts = [p for p in re.split(r"(?<=[.!?])\s+", text) if p]
chunks, cur = [], ""
for p in parts:
    if len(cur) + len(p) > 300 and cur: chunks.append(cur); cur = p
    else: cur = (cur + " " + p).strip()
if cur: chunks.append(cur)
kw = dict(speaker=speaker, language="English")
ins = os.environ.get("QWEN_TTS_INSTRUCT")
if ins and size != "0.6B": kw["instruct"] = ins
out, sr = [], None
for c in chunks:
    wavs, sr = m.generate_custom_voice(text=c, **kw)
    out += [wavs[0], np.zeros(int(sr * .25), dtype=wavs[0].dtype)]
audio = np.concatenate(out[:-1])
# trim leading/trailing silence (the 0.6B model starts with ~2 s of it), keeping 0.1 s
# by 20 ms windows against the loudest one: the model's "silence" carries noise above a fixed level
win = int(sr * .02); n = len(audio) // win
rms = np.sqrt(np.mean(audio[: n * win].reshape(n, win).astype(np.float64) ** 2, axis=1))
loud = np.flatnonzero(rms > rms.max() * .08)
if loud.size:
    pad = int(sr * .1); audio = audio[max(0, loud[0] * win - pad): (loud[-1] + 1) * win + pad]
sf.write(a.output, audio, sr)
print(f"{repo} speaker={speaker} device={dev} load={t1-t0:.0f}s synth={time.time()-t1:.0f}s audio={len(audio)/sr:.1f}s", file=sys.stderr)

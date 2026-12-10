#!/usr/bin/env python3
"""Kokoro-82M narration (github.com/hexgrad/kokoro) with narrate.sh's interface:

    kokoro_tts.py TEXT_FILE -o OUT.wav -m kokoro:<voice>       e.g. kokoro:am_michael, kokoro:bm_george

Local, CPU is fast enough (weights from Hugging Face hexgrad/Kokoro-82M, cached). 24 kHz output.
Env: KOKORO_SPEED (default 1.0), KOKORO_URL_SPEED (default 0.78), KOKORO_DEVICE (default cpu).

Pronunciations: pronunciations.json from the brand layers ({"Trino": "tɹˈinO"}; see brand.py) are applied as Kokoro's inline
`[word](/phonemes/)` markup, so a word is said the same way everywhere and never spelled letter by letter.
Web addresses (example.dev/docs, github.com/org/repo, https://…) are spoken on their own:
slower (KOKORO_URL_SPEED), with "dot", "slash" and "dash" said, and a short pause before and after, so a
listener can write them down. narration.txt keeps the address as written (the subtitles show it as such).
`kokoro_tts.py --show "text"` prints the segments and phonemes Kokoro will speak (no audio)."""
import argparse, json, os, re, sys, time, warnings
warnings.filterwarnings("ignore")
import numpy as np, soundfile as sf
from kokoro import KPipeline

SR = 24000
URL = re.compile(r"(?:https?://)?(?:[a-z0-9-]+\.)+(?:dev|com|org|io|net|ai|app)(?:/[A-Za-z0-9._/-]*[A-Za-z0-9/])?", re.I)

ap = argparse.ArgumentParser()
ap.add_argument("text", nargs="?"); ap.add_argument("-o", "--output"); ap.add_argument("--show")
ap.add_argument("-m", "--model", default="kokoro:am_michael")
a = ap.parse_args()
voice = a.model.split(":", 1)[1]
text = a.show if a.show else open(a.text, encoding="utf-8").read().strip()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import brand  # noqa: E402  (brands/*/pronunciations.json, merged; see brand.py)
LEX = brand.pronunciations()


def lexicon(s):
    for word, ph in sorted(LEX.items(), key=lambda kv: -len(kv[0])):   # longer words first ("Talend's" before "Talend")
        s = re.sub(rf"(?<![\w\[]){re.escape(word)}(?![\w\]'’])", f"[{word}](/{ph}/)", s)
    return s


def spoken_url(u):
    """example.dev/docs -> 'example dot dev, slash, docs' (commas give Kokoro its pauses)."""
    u = re.sub(r"^https?://", "", u).rstrip("/")
    host, _, path = u.partition("/")
    words = [" dot ".join(host.split("."))]
    for seg in [p for p in path.split("/") if p]:
        words.append("slash, " + " dot ".join(x.replace("-", " dash ").replace("_", " underscore ") for x in seg.split(".")))
    return ", ".join(words) + "."


# [(text, is_url)] in order
segs, pos = [], 0
for m in URL.finditer(text):
    if m.start() > pos: segs.append((text[pos:m.start()], False))
    segs.append((spoken_url(m.group(0)), True)); pos = m.end()
if pos < len(text): segs.append((text[pos:], False))
segs = [(s.strip(), u) for s, u in segs if s.strip(" ,.")]

t0 = time.time()
pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M", device=os.environ.get("KOKORO_DEVICE", "cpu"))   # a: American, b: British; CPU by default
if a.show:
    for s, u in segs:
        print(("URL  " if u else "     ") + s, "->", " ".join(r.phonemes for r in pipe(lexicon(s), voice=voice)))
    sys.exit()
speed, url_speed = float(os.environ.get("KOKORO_SPEED", "1.0")), float(os.environ.get("KOKORO_URL_SPEED", "0.78"))
pause = np.zeros(int(SR * .3), dtype=np.float32)
out = []
for s, u in segs:
    audio = np.concatenate([np.asarray(p, dtype=np.float32) for _, _, p in
                            pipe(lexicon(s), voice=voice, speed=url_speed if u else speed, split_pattern=r"\n+")])
    out += [pause, audio, pause] if u else [audio]
sf.write(a.output, np.concatenate(out), SR)
print(f"kokoro voice={voice} time={time.time()-t0:.1f}s audio={sum(len(x) for x in out)/SR:.1f}s", file=sys.stderr)

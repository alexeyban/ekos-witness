#!/usr/bin/env python3
"""Render anim/scenes/<id>.html frame by frame into anim/clips/<id>.mp4 (silent, 1920x1080, 30 fps).

    render.py <id> [<id> ...] [--frames-at 1.5,12] [--fps 30]

The scene length is the stage's: HEAD + narration + TAIL (as make_video.py). Words come from
Whisper (anim/timing/<id>.json). --frames-at writes PNG stills instead (for checking)."""
import argparse, json, math, os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ANIM = Path(__file__).resolve().parent
DEMO = ANIM.parent
os.environ.setdefault("DEMO", str(DEMO))
for p in (DEMO / "tools", Path(os.environ.get("WITNESS_SKILL", "/nonexistent")) / "scripts", ANIM.parent):   # brand.py
    if (p / "brand.py").exists():
        sys.path.insert(0, str(p)); break
import brand  # noqa: E402
BRAND = {**brand.config(), "aliases": brand.aliases()}
BRAND_CSS = brand.css()
HEAD, TAIL, FPS = 0.6, 0.9, 30


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]))


def scene_data(sid):
    step = DEMO / "steps" / sid
    words = []
    tj = ANIM / "timing" / f"{sid}.json"
    if tj.exists():
        for s in json.loads(tj.read_text())["segments"]:
            words += [{"word": w["word"], "start": w["start"], "end": w["end"]} for w in s.get("words", [])]
    total = HEAD + dur(step / "narration.wav") + TAIL
    return {"id": sid, "words": words, "head": HEAD, "total": total,
            "narration": (step / "narration.txt").read_text()}


def render(sid, stills=None, fps=FPS, check=False):
    data = scene_data(sid)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1920, "height": 1080})
        page.add_init_script(f"window.SCENE = {json.dumps(data)}; window.BRAND = {json.dumps(BRAND)};")
        page.goto((ANIM / "scenes" / f"{sid}.html").as_uri())
        if BRAND_CSS:
            page.add_style_tag(content=BRAND_CSS)
        page.evaluate("document.fonts.ready")
        page.wait_for_function("Array.from(document.images).every(i => i.complete)")
        page.wait_for_timeout(300)
        miss = page.evaluate("E.missing")
        if miss:
            print(f"[{sid}] cues not matched in words: {miss}", file=sys.stderr)
        if check:
            probs = page.evaluate("""(total) => {
              const sel = '.sticker,.card,.title-xl,.label,.mini,.box,.chipbox,.qa';
              const out = [];
              for (let t = 0; t < total; t += 0.5) {
                render(t);
                const vis = [...document.querySelectorAll(sel)].filter(e => {
                  const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || +cs.opacity < .6) return false;
                  let p = e.parentElement; while (p) { const c = getComputedStyle(p); if (c.visibility === 'hidden' || +c.opacity < .6) return false; p = p.parentElement; }
                  return !e.closest('[data-nocheck]');
                }).map(e => ({ e, r: e.getBoundingClientRect(), n: (e.className + ':' + e.textContent.trim().slice(0, 28)) }));
                for (const a of vis) {
                  if (a.r.left < -2 || a.r.top < -2 || a.r.right > 1922 || a.r.bottom > 1082) out.push(`${t.toFixed(1)} off-frame ${a.n}`);
                  if (t >= .5 && t <= 4.8 && a.r.left < 1300 && a.r.bottom > 830) out.push(`${t.toFixed(1)} under title strip ${a.n}`);
                }
                for (let i = 0; i < vis.length; i++) for (let j = i + 1; j < vis.length; j++) {
                  const a = vis[i], b = vis[j];
                  if (a.e.contains(b.e) || b.e.contains(a.e)) continue;
                  const ox = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left), oy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
                  if (ox > 12 && oy > 12) out.push(`${t.toFixed(1)} overlap ${a.n} | ${b.n}`);
                }
              }
              const seen = new Map(); for (const o of out) { const k = o.slice(o.indexOf(' ') + 1); if (!seen.has(k)) seen.set(k, o.split(' ')[0]); }
              return [...seen].map(([k, t]) => `from ${t}s: ${k}`);
            }""", data["total"])
            print(f"[{sid}] layout check: {len(probs)} issue(s)")
            for p_ in probs: print("   ", p_)
            b.close(); return
        if stills is not None:
            out = ANIM / "stills"; out.mkdir(exist_ok=True)
            for t in stills:
                page.evaluate(f"render({t})")
                page.screenshot(path=str(out / f"{sid}@{t:05.1f}.png"))
            b.close(); return
        n = math.ceil(data["total"] * fps)
        clip = ANIM / "clips" / f"{sid}.mp4"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg",
                               "-framerate", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                               "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(fps), str(clip)],
                              stdin=subprocess.PIPE)
        t0 = time.time()
        for i in range(n):
            page.evaluate(f"render({i / fps})")
            ff.stdin.write(page.screenshot(type="jpeg", quality=93))
        ff.stdin.close(); ff.wait()
        b.close()
        print(f"[{sid}] {n} frames, {data['total']:.1f} s, rendered in {time.time() - t0:.0f} s → {clip}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--frames-at")
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stills = [float(x) for x in a.frames_at.split(",")] if a.frames_at else None
    for sid in a.ids:
        render(sid, stills, a.fps, a.check)

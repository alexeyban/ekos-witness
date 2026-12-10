#!/usr/bin/env python3
"""The animated cut: like tools/make_video.py, but a stage with anim/clips/<id>.mp4 uses that clip
as its picture (no Ken Burns). Same title overlay, fades, audio and subtitles.

    python3 anim/make_video_anim.py [--name demo-animated] [--only 03-some-step] [--force]
"""
import argparse, concurrent.futures as cf, os, subprocess, sys
from pathlib import Path

ANIM = Path(__file__).resolve().parent
DEMO = ANIM.parent
os.environ.setdefault("DEMO", str(DEMO))
# make_video.py: $DEMO/tools (the symlink to the skill's scripts/) or the skill itself
for p in (DEMO / "tools", Path(os.environ.get("WITNESS_SKILL", "/nonexistent")) / "scripts", ANIM.parent):
    if (p / "make_video.py").exists():
        sys.path.insert(0, str(p)); break
import make_video as mv  # noqa: E402


def build_clip_segment(st, root: Path, seg_dir: Path, clip: Path, force: bool) -> Path:
    out = seg_dir / f"{st.id}.mp4"
    wav = root / st.audio
    if not force and out.exists() and all(out.stat().st_mtime > p.stat().st_mtime for p in [wav, clip]):
        return out
    speech = mv.duration(wav)
    total = mv.HEAD + speech + mv.TAIL
    chains = [f"[0:v]fps={mv.FPS},scale={mv.W}:{mv.H}:flags=lanczos,setsar=1,format=yuv420p,"
              f"tpad=stop_mode=clone:stop_duration=2[s0]"]
    post = []
    if not st.id.startswith("00") and not st.id.startswith("01"):
        number, _, _ = st.id.partition("-")
        (seg_dir / f"{st.id}.num.txt").write_text(mv.STEP_LABEL.format(n=number))
        (seg_dir / f"{st.id}.title.txt").write_text(st.title)
        a = mv.alpha(mv.TITLE_IN, min(mv.TITLE_OUT, total - mv.FADE))
        num, ttl = seg_dir / f"{st.id}.num.txt", seg_dir / f"{st.id}.title.txt"
        anim = mv.BRAND.get("anim", {})
        box = f"box=1:boxcolor=0x{anim.get('title_box', '1b2450@0.85')}:boxborderw=18"
        post.append(f"drawtext=fontfile={mv.FONT_BOLD}:textfile={num}:{box}:"
                    f"fontcolor=0x{anim.get('label_color', 'ffd166')}:fontsize=30:x=88:y=h-226:alpha='{a}'")
        post.append(f"drawtext=fontfile={mv.FONT_BOLD}:textfile={ttl}:{box}:"
                    f"fontcolor=white:fontsize=46:x=88:y=h-160:alpha='{a}'")
    post.append(f"fade=t=in:st=0:d={mv.FADE},fade=t=out:st={total - mv.FADE:.3f}:d={mv.FADE}")
    chains.append(f"[s0]{','.join(post)}[v]")
    chains.append(f"[1:a]aresample=48000,aformat=channel_layouts=stereo,"
                  f"adelay={int(mv.HEAD * 1000)}|{int(mv.HEAD * 1000)},apad,"
                  f"afade=t=out:st={total - mv.FADE:.3f}:d={mv.FADE}[a]")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-i", str(wav),
           "-filter_complex", ";".join(chains), "-map", "[v]", "-map", "[a]",
           "-t", f"{total:.3f}", "-r", str(mv.FPS),
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="demo-animated")
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    p = mv.ReviewParser(); p.feed((DEMO / "review.html").read_text())
    stages = [s for s in p.stages if s.audio and s.shots]
    out_dir = DEMO / "video"; seg_dir = out_dir / "segments-animated"; seg_dir.mkdir(parents=True, exist_ok=True)

    def one(st):
        clip = ANIM / "clips" / f"{st.id}.mp4"
        if clip.exists():
            return build_clip_segment(st, DEMO, seg_dir, clip, a.force), "animated"
        return mv.build_segment(st, DEMO, seg_dir, False, a.force), "stills"
    todo = [s for s in stages if not a.only or s.id in a.only.split(",")]
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for st, (seg, kind) in zip(todo, pool.map(one, todo)):
            print(f"  {st.id:<20} {mv.duration(seg):6.1f} s  {kind}")
    if a.only:
        return
    items, t = [], 0.0
    for s in stages:
        items += mv.cues(s.narration, t + mv.HEAD, mv.duration(DEMO / s.audio))
        t += mv.duration(seg_dir / f"{s.id}.mp4")
    srt = out_dir / f"{a.name}.srt"; mv.write_srt(srt, items)
    listing = out_dir / "segments-animated.txt"
    listing.write_text("".join(f"file '{(seg_dir / (s.id + '.mp4')).resolve()}'\n" for s in stages))
    final = out_dir / f"{a.name}.mp4"
    meta = mv.evidence_metadata(DEMO)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-i", str(srt), "-map", "0", "-map", "1", "-c", "copy", "-c:s", "mov_text",
                    "-metadata:s:s:0", "language=eng", *meta, "-movflags", "+faststart", str(final)], check=True)
    print(f"{final}  {mv.duration(final):.1f} s; subtitles {srt}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Assemble the demo video from review.html: one segment per stage, then one MP4.

    DEMO=<demo dir> make_video.py [--html review.html] [--name demo] [--out video/] [--burn-subs] [--jobs 3] [--force]
                  [--only 06-run,07-reconcile]

Per stage, read from the review page (its order is the video's order):
  - the narration WAV sets the stage's length (plus a short pause before and after);
  - the stage's screenshots share that time (evenly, or by the weights in shots.txt), each with a slow eased zoom or pan
    (Ken Burns), crossfading into the next;
  - the stage title fades in at the lower left for a few seconds (not on the title card);
  - the stage fades in from and out to black.
Subtitles come from the narration text, with the spellings written for the TTS voice turned
back ("sequel" → SQL, "D B T" → dbt), timed by sentence length inside the WAV. They are muxed
as a soft track and written beside the video as .srt; --burn-subs draws them into the picture.

Segments are cached in <out>/segments/ and rebuilt only when an input is newer (or --force).
Needs ffmpeg/ffprobe with zoompan, xfade, drawtext (and libass for --burn-subs).
Fonts: $WITNESS_FONT / $WITNESS_FONT_BOLD (default DejaVu Sans). Colours and the step label: brand.json.
"""
import argparse
import concurrent.futures as cf
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402
import evidence  # noqa: E402

W, H, FPS = 1920, 1080, 30
HEAD, TAIL = 0.6, 0.9          # silence before / after each narration (s)
XFADE = 0.6                    # crossfade between shots of one stage (s)
FADE = 0.45                    # fade from / to black at stage edges (s)
ZOOM = 0.04                    # how far a shot zooms (fraction of the frame); pans stay
                               # between the left edge and centre, so text keeps its margin
TITLE_IN, TITLE_OUT = 0.5, 4.8  # when the stage title shows (s into the stage)
FONT = os.environ.get("WITNESS_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
FONT_BOLD = os.environ.get("WITNESS_FONT_BOLD", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
BRAND = brand.config()
ACCENT = "0x" + BRAND.get("video", {}).get("accent", "7fd1b9")
TITLE_BOX = BRAND.get("video", {}).get("title_box", "black@0.66")
STEP_LABEL = BRAND.get("step_label", "STEP {n}")

# The narration is spelled for the TTS voice; subtitles are read, not heard. The pairs come from
# the brand layers (brands/default/spoken.tsv, brands/$BRAND/, $DEMO/brand/) — see brand.py.
SPOKEN = brand.spoken()


@dataclass
class Stage:
    id: str
    title: str = ""
    audio: str = ""
    shots: list = field(default_factory=list)
    narration: list = field(default_factory=list)


class ReviewParser(HTMLParser):
    """The stages of review.html: <section id> with h2 (span.id + title), audio, .narr p, img."""

    def __init__(self):
        super().__init__()
        self.stages, self.cur, self.mode, self.buf = [], None, None, ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section" and a.get("id"):
            self.cur = Stage(a["id"])
            self.stages.append(self.cur)
        elif self.cur is None:
            return
        elif tag == "h2":
            self.mode, self.buf = "h2", ""
        elif tag == "span" and self.mode == "h2" and a.get("class") == "id":
            self.mode = "h2-id"
        elif tag == "audio" and a.get("src"):
            self.cur.audio = a["src"]
        elif tag == "div" and a.get("class") == "narr":
            self.mode = "narr"
        elif tag == "p" and self.mode == "narr":
            self.mode, self.buf = "narr-p", ""
        elif tag == "img" and a.get("src"):
            self.cur.shots.append(a["src"])

    def handle_endtag(self, tag):
        if tag == "span" and self.mode == "h2-id":
            self.mode, self.buf = "h2", ""
        elif tag == "h2" and self.mode == "h2":
            self.cur.title, self.mode = self.buf.strip(), None
        elif tag == "p" and self.mode == "narr-p":
            self.cur.narration.append(self.buf.strip())
            self.mode = "narr"
        elif tag == "div" and self.mode == "narr":
            self.mode = None

    def handle_data(self, data):
        if self.mode in ("h2", "narr-p"):
            self.buf += data


def duration(path: Path) -> float:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(path)])
    return float(out.strip())


def readable(text: str) -> str:
    for pat, rep in SPOKEN:
        text = re.sub(pat, rep, text)
    return text


def cues(paragraphs, start: float, length: float, max_chars=84):
    """(start, end, text) per sentence chunk, timed by its share of the characters."""
    chunks = []
    for p in paragraphs:
        for sentence in re.split(r"(?<=[.!?])\s+", readable(p)):
            # Split into as few chunks as fit, with balanced lengths, so no chunk is a stray word.
            words = sentence.split()
            if not words:
                continue
            n = max(1, -(-len(sentence) // max_chars))
            while True:
                target, parts, line = len(sentence) / n, [], ""
                for w in words:
                    if line and len(line) + 1 + len(w) > target + 8 and len(parts) < n - 1:
                        parts.append(line)
                        line = w
                    else:
                        line = f"{line} {w}".strip()
                parts.append(line)
                if all(len(x) <= max_chars for x in parts) or n > len(words):
                    break
                n += 1
            chunks.extend(parts)
    total = sum(len(c) for c in chunks) or 1
    t, out = start, []
    for c in chunks:
        d = length * len(c) / total
        out.append((t, t + d, wrap(c)))
        t += d
    return out


def wrap(text: str, width=46) -> str:
    """Two balanced lines for a long cue."""
    if len(text) <= width:
        return text
    words, best = text.split(), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = abs(len(a) - len(b))
        if best is None or score < best[0]:
            best = (score, f"{a}\n{b}")
    return best[1]


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(path: Path, items):
    path.write_text("".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n\n"
                            for i, (a, b, t) in enumerate(items, 1)))


def motion(i: int, frames: int) -> tuple[str, str, str]:
    """zoompan z/x/y for shot i: eased zoom in, zoom out, pan right, pan left — in turn.
    Pans run between the left edge and the centre: terminal text starts at the left."""
    e = f"(0.5-0.5*cos(PI*on/{max(frames - 1, 1)}))"   # 0 → 1, eased
    centre_x, centre_y = "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    kind = i % 4
    if kind == 0:
        return f"1+{ZOOM}*{e}", centre_x, centre_y
    if kind == 1:
        return f"1+{ZOOM}*(1-{e})", centre_x, centre_y
    if kind == 2:
        return f"1+{ZOOM}", f"{centre_x}*{e}", centre_y
    return f"1+{ZOOM}", f"{centre_x}*(1-{e})", centre_y


def alpha(t0: float, t1: float, f=0.5) -> str:
    return (f"if(lt(t,{t0}),0,if(lt(t,{t0 + f}),(t-{t0})/{f},"
            f"if(lt(t,{t1 - f}),1,if(lt(t,{t1}),({t1}-t)/{f},0))))")


def shot_weights(root: Path, st: Stage) -> list:
    """Per-shot weights from manifest.json (shots.txt `shot-2.png 2`); 1.0 where none is given."""
    try:
        import json
        steps = json.loads((root / "manifest.json").read_text())
        steps = steps.get("steps", steps) if isinstance(steps, dict) else steps
        found = {}
        for step in steps:
            for sh in step.get("shots", []):
                if isinstance(sh, dict):
                    found[sh["path"]] = float(sh.get("weight", 1.0))
        return [max(found.get(s, 1.0), 0.05) for s in st.shots]
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return [1.0] * len(st.shots)


def build_segment(st: Stage, root: Path, seg_dir: Path, burn: bool, force: bool) -> Path:
    out = seg_dir / f"{st.id}.mp4"
    wav = root / st.audio
    shots = [root / s for s in st.shots]
    shots_txt = wav.parent / "shots.txt"                  # weights live there: a change must rebuild
    deps = [wav, *shots] + ([shots_txt] if shots_txt.exists() else [])
    if (not force and out.exists()
            and all(out.stat().st_mtime > p.stat().st_mtime for p in deps)):
        return out
    speech = duration(wav)
    total = HEAD + speech + TAIL
    n = len(shots)
    w = shot_weights(root, st)
    visible = total + (n - 1) * XFADE                     # all shots' own lengths, overlaps included
    lengths = [max(visible * wi / sum(w), 2 * XFADE + 0.5) for wi in w]
    lengths[-1] += visible - sum(lengths)                 # keep the sum exact after the floor

    cmd = ["ffmpeg", "-v", "error", "-y"]
    for s, each in zip(shots, lengths):
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{each:.3f}", "-i", str(s)]
    cmd += ["-i", str(wav)]

    chains = []
    for i in range(n):
        z, x, y = motion(i, int(round(lengths[i] * FPS)))
        chains.append(
            f"[{i}:v]scale={W * 2}:{H * 2}:flags=lanczos,"
            f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS},"
            f"setsar=1,format=yuv420p[s{i}]")
    last, offset = "s0", 0.0
    for i in range(1, n):
        offset += lengths[i - 1] - XFADE
        chains.append(f"[{last}][s{i}]xfade=transition=fade:duration={XFADE}:"
                      f"offset={offset:.3f}[x{i}]")
        last = f"x{i}"

    post = []
    if not st.id.startswith("00"):
        number, _, _ = st.id.partition("-")
        badge = (root / st.audio).parent / "badge.txt"      # optional: when scenes are not the product's steps
        label = badge.read_text().strip() if badge.exists() else STEP_LABEL.format(n=number)
        (seg_dir / f"{st.id}.num.txt").write_text(label)
        (seg_dir / f"{st.id}.title.txt").write_text(st.title)
        a = alpha(TITLE_IN, min(TITLE_OUT, total - FADE))
        num, ttl = seg_dir / f"{st.id}.num.txt", seg_dir / f"{st.id}.title.txt"
        box = f"box=1:boxcolor={TITLE_BOX}:boxborderw=18"
        post.append(f"drawtext=fontfile={FONT_BOLD}:textfile={num}:{box}:"
                    f"fontcolor={ACCENT}:fontsize=30:x=88:y=h-226:alpha='{a}'")
        post.append(f"drawtext=fontfile={FONT_BOLD}:textfile={ttl}:{box}:"
                    f"fontcolor=white:fontsize=46:x=88:y=h-160:alpha='{a}'")
    if burn:
        local = seg_dir / f"{st.id}.srt"
        write_srt(local, cues(st.narration, HEAD, speech))
        post.append(f"subtitles={local}:force_style='FontName=DejaVu Sans,FontSize=22,"
                    "PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=3,"
                    "Outline=8,Shadow=0,MarginV=36'")
    post.append(f"fade=t=in:st=0:d={FADE},fade=t=out:st={total - FADE:.3f}:d={FADE}")
    chains.append(f"[{last}]{','.join(post)}[v]")
    chains.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,"
                  f"adelay={int(HEAD * 1000)}|{int(HEAD * 1000)},apad,"
                  f"afade=t=out:st={total - FADE:.3f}:d={FADE}[a]")

    cmd += ["-filter_complex", ";".join(chains), "-map", "[v]", "-map", "[a]",
            "-t", f"{total:.3f}", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
            str(out)]
    subprocess.run(cmd, check=True)
    return out


def evidence_metadata(root: Path) -> list:
    """ffmpeg -metadata args carrying the evidence id; warns when the files changed since evidence.json."""
    eid, probs = evidence.check(root)
    for p in probs[:10]:
        print(f"  evidence: {p}", file=sys.stderr)
    if probs:
        print(f"  evidence: {len(probs)} problem(s) — run `witness review` again before publishing", file=sys.stderr)
    if not eid:
        return []
    return ["-metadata", f"comment={evidence.NAME} evidence sha256:{eid}",
            "-metadata", f"description=Every shot from a recorded run; evidence sha256:{eid}"]


def main():
    here = Path(os.environ.get("DEMO", "."))
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--html", type=Path, default=here / "review.html")
    ap.add_argument("--out", type=Path, default=here / "video")
    ap.add_argument("--name", default="demo")
    ap.add_argument("--burn-subs", action="store_true")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", help="comma-separated stage ids: build just these segments")
    a = ap.parse_args()

    p = ReviewParser()
    p.feed(a.html.read_text())
    stages = [s for s in p.stages if s.audio and s.shots]
    if not stages:
        sys.exit(f"no stages with audio and shots in {a.html}")
    root = a.html.parent
    seg_dir = a.out / ("segments-burned" if a.burn_subs else "segments")
    seg_dir.mkdir(parents=True, exist_ok=True)
    if a.only:
        wanted = set(a.only.split(","))
        stages_to_build = [s for s in stages if s.id in wanted]
    else:
        stages_to_build = stages

    print(f"{len(stages)} stages from {a.html.name}; building {len(stages_to_build)} segment(s)")
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        futures = {pool.submit(build_segment, s, root, seg_dir, a.burn_subs, a.force): s
                   for s in stages_to_build}
        for f in cf.as_completed(futures):
            s = futures[f]
            print(f"  {s.id:<16} {duration(f.result()):6.1f} s  {len(s.shots)} shot(s)")
    if a.only:
        return

    # Subtitles for the whole video: each stage's cues shifted by the stages before it.
    items, t = [], 0.0
    for s in stages:
        seg = seg_dir / f"{s.id}.mp4"
        speech = duration(root / s.audio)
        items += cues(s.narration, t + HEAD, speech)
        t += duration(seg)
    srt = a.out / f"{a.name}.srt"
    write_srt(srt, items)

    meta = evidence_metadata(root)
    listing = a.out / "segments.txt"
    listing.write_text("".join(f"file '{(seg_dir / (s.id + '.mp4')).resolve()}'\n" for s in stages))
    final = a.out / f"{a.name}{'-burned' if a.burn_subs else ''}.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing)]
    if a.burn_subs:
        cmd += ["-c", "copy"]
    else:
        cmd += ["-i", str(srt), "-map", "0", "-map", "1", "-c", "copy", "-c:s", "mov_text",
                "-metadata:s:s:0", "language=eng"]
    cmd += [*meta, "-movflags", "+faststart", str(final)]
    subprocess.run(cmd, check=True)
    print(f"{final}  {duration(final):.1f} s ({int(duration(final) // 60)} min "
          f"{duration(final) % 60:.0f} s); subtitles {srt}")


if __name__ == "__main__":
    main()

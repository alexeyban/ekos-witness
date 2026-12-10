#!/usr/bin/env python3
"""Render captured terminal output (with ANSI colours) as 1920x1080 dark terminal screenshots.

    term_shot.py OUTPUT.txt "the command as typed" OUT_PREFIX [--hl 3-5,12] [--lines 1-40]
                 [--break 20,41] [--font 22] [--cwd ~/project] [--user me@host] [--lh 1.4]

Writes OUT_PREFIX-1.png, OUT_PREFIX-2.png ... (one per frame; long output is split at blank lines
where possible, never by shrinking the font below 20 px). Line numbers for --hl/--lines/--break are
1-based lines of OUTPUT.txt. Prints the written paths.

    term_shot.py --card CARD.html OUT.png      # render a title/closing card body with the same palette
"""
import argparse
import html
import os
import re
import sys
from pathlib import Path

from ansi2html import Ansi2HTMLConverter
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provenance import rel, sha256, sidecar  # noqa: E402

W, H = 1920, 1080
PAD_X, PAD_Y = 64, 48

CSS = """
:root { --bg:#0f1419; --fg:#d7dae0; --dim:#7a8291; --accent:#7fd1b9; --hl:rgba(255,214,102,.13);
        --hlbar:#ffd666; --chrome:#1a2029; }
* { box-sizing:border-box; }
html,body { margin:0; width:%(W)dpx; height:%(H)dpx; background:var(--bg); color:var(--fg); overflow:hidden; }
body { font-family:%(FAM)s; font-size:%(F)dpx; }
.bar { height:44px; background:var(--chrome); display:flex; align-items:center; padding:0 20px; gap:10px; }
.dot { width:14px; height:14px; border-radius:50%%; }
.bar .t { color:var(--dim); font-size:17px; margin-left:16px; }
.term { padding:%(PY)dpx %(PX)dpx; }
.prompt { margin-bottom:14px; white-space:pre-wrap; overflow-wrap:anywhere; line-height:1.4; }
.prompt .u { color:var(--accent); } .prompt .p { color:#82aaff; }
.l { white-space:pre-wrap; overflow-wrap:anywhere; line-height:%(LH)s; min-height:%(LH)sem; padding:0 10px;
     margin:0 -10px; border-left:4px solid transparent; }
.l.hl { background:var(--hl); border-left-color:var(--hlbar); }
.more { color:var(--dim); margin-top:10px; font-style:italic; }
.card { height:%(H)dpx; display:flex; flex-direction:column; justify-content:center; padding:0 160px;
        font-family:'Inter','DejaVu Sans',sans-serif; }
.card h1 { font-size:76px; margin:0 0 28px; font-weight:700; letter-spacing:-1px; }
.card h1 .a { color:var(--accent); }
.card .sub { font-size:34px; color:var(--dim); margin:0 0 18px; }
.card .row { font-size:30px; margin:14px 0; line-height:1.4; }
.card .k { color:var(--accent); font-weight:600; }
.card .foot { margin-top:56px; font-size:26px; color:var(--dim);
              font-family:'JetBrains Mono','DejaVu Sans Mono',monospace; }
"""

SGR = re.compile(r"\x1b\[([0-9;]*)m")
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
NON_SGR = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-ln-~]|\x1b[()][A-Z0-9]|\x00")
WIDE = "'DejaVu Sans Mono','Liberation Mono',monospace"
NARROW = "'Ubuntu Mono',monospace"
FAMILY = [WIDE]
LH = ["1.4"]



def ranges(spec):
    out = set()
    for part in filter(None, (spec or "").split(",")):
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    return out


def ansi_lines(text):
    """Convert to per-line HTML, carrying SGR state across line breaks."""
    conv = Ansi2HTMLConverter(inline=True, dark_bg=True, scheme="dracula")
    active = []
    out = []
    for raw in text.split("\n"):
        prefix = "".join(active)
        for m in SGR.finditer(raw):
            if m.group(1) in ("", "0"):
                active = []
            else:
                active.append(m.group(0))
        body = conv.convert(prefix + raw + "\x1b[0m", full=False)
        out.append(body if raw.strip() else "&nbsp;")
    return out


PROMPT_USER = [os.environ.get("DEMO_PROMPT_USER", "user@demo")]


def page_html(cmd, cwd, lines, hl, font, more=None):
    css = CSS % {"W": W, "H": H, "F": font, "PX": PAD_X, "PY": PAD_Y, "FAM": FAMILY[0], "LH": LH[0]}
    cmd_lines = cmd.split("\n")
    prompt = f'<span class="u">{html.escape(PROMPT_USER[0])}</span>:<span class="p">{html.escape(cwd)}</span>$ '
    p = prompt + html.escape(cmd_lines[0])
    for c in cmd_lines[1:]:
        p += "\n&gt; " + html.escape(c)
    body = "".join(
        f'<div class="l{" hl" if n in hl else ""}" data-n="{n}">{h}</div>' for n, h in lines
    )
    if more:
        body += f'<div class="more">{html.escape(more)}</div>'
    return (
        f"<!doctype html><html><head><meta charset=utf-8><style>{css}</style></head><body>"
        '<div class="bar"><span class="dot" style="background:#ff5f56"></span>'
        '<span class="dot" style="background:#ffbd2e"></span><span class="dot" style="background:#27c93f"></span>'
        f'<span class="t">{html.escape(cwd)}</span></div>'
        f'<div class="term"><div class="prompt">{p}</div>{body}</div></body></html>'
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output", nargs="?")
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("prefix", nargs="?")
    ap.add_argument("--hl", default="")
    ap.add_argument("--lines", default="")
    ap.add_argument("--break", dest="brk", default="")
    ap.add_argument("--font", type=int, default=22)
    ap.add_argument("--cwd", default=os.environ.get("DEMO_PROMPT_CWD", "~/project"))
    ap.add_argument("--user", default=None, help="prompt user@host (default $DEMO_PROMPT_USER)")
    ap.add_argument("--card")
    ap.add_argument("--card-out")
    ap.add_argument("--lh", default="1.4")
    ap.add_argument("--wrap", action="store_true", help="keep DejaVu and let long lines wrap")
    a = ap.parse_args()
    LH[0] = a.lh
    if a.user:
        PROMPT_USER[0] = a.user
    if a.font < 20:
        sys.exit("font below 20 px is not allowed")

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        page = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)

        if a.card:
            css = CSS % {"W": W, "H": H, "F": a.font, "PX": PAD_X, "PY": PAD_Y, "FAM": FAMILY[0], "LH": LH[0]}
            body = Path(a.card).read_text()
            page.set_content(f"<!doctype html><html><head><meta charset=utf-8><style>{css}</style></head>"
                             f"<body>{body}</body></html>")
            page.screenshot(path=a.card_out or a.output)
            sidecar(a.card_out or a.output, kind="card", source=rel(a.card), source_sha256=sha256(a.card))
            print(a.card_out or a.output)
            return

        text = NON_SGR.sub("", Path(a.output).read_text(errors="replace")).rstrip("\n")
        conv = ansi_lines(text)
        numbered = list(enumerate(conv, start=1))
        # Auto-fit: DejaVu (0.6 em) at the requested size if the widest line fits, else Ubuntu Mono
        # (0.5 em) at the largest size >= 20 px that fits; never below 20 px (lines then wrap).
        usable = W - 2 * PAD_X - 24
        widest = max((len(ANSI.sub("", l)) for i, l in enumerate(text.split("\n"), 1)
                      if not ranges(a.lines) or i in ranges(a.lines)), default=0)
        if a.wrap or widest * 0.6 * a.font <= usable:
            pass
        else:
            FAMILY[0] = NARROW
            a.font = max(20, min(a.font + 2, int(usable / (widest * 0.5))))
        keep = ranges(a.lines)
        if keep:
            numbered = [x for x in numbered if x[0] in keep]
        hl = ranges(a.hl)
        forced = ranges(a.brk)

        # Measure every line's rendered height once, then pack frames.
        page.set_content(page_html(a.cmd, a.cwd, numbered, hl, a.font))
        tops = page.eval_on_selector_all(
            ".l", "els => els.map(e => [+e.dataset.n, e.getBoundingClientRect().height])")
        first_top = page.eval_on_selector(".l", "e => e.getBoundingClientRect().top") if numbered else 0
        budget = H - first_top - PAD_Y - 40  # room for a "continued" note
        frames, cur, used = [], [], 0.0
        heights = dict(tops)
        for idx, (n, h) in enumerate(numbered):
            hh = heights[n]
            if cur and (used + hh > budget or n in forced):
                # prefer to break at the last blank line in the bottom third of the frame
                cut = len(cur)
                if n not in forced:
                    for j in range(len(cur) - 1, int(len(cur) * 0.6), -1):
                        if cur[j][1] == "&nbsp;":
                            cut = j + 1
                            break
                frames.append(cur[:cut])
                cur = cur[cut:]
                used = sum(heights[m] for m, _ in cur)
            cur.append((n, h))
            used += hh
        if cur:
            frames.append(cur)

        outs = []
        for i, fr in enumerate(frames, start=1):
            more = f"(continued — {i}/{len(frames)})" if len(frames) > 1 and i < len(frames) else None
            page.set_content(page_html(a.cmd, a.cwd, fr, hl, a.font, more))
            p = f"{a.prefix}-{i}.png"
            page.screenshot(path=p)
            sidecar(p, kind="terminal", source=rel(a.output), source_sha256=sha256(a.output),
                    command_as_typed=a.cmd, source_lines=[n for n, _ in fr],
                    highlighted=sorted(hl), frame=f"{i}/{len(frames)}")
            outs.append(p)
        br.close()
    print("\n".join(outs))


if __name__ == "__main__":
    main()

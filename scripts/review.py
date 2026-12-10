#!/usr/bin/env python3
"""$DEMO/review.html from manifest.json: per step its shots, narration and an audio player.
A step's optional note.txt (a deviation, a re-take, a crop) is shown in yellow under its title.
With evidence.json (evidence.py), each step also shows its commands, where every shot came from,
the hashes and any warnings; the page header shows the evidence id.
make_video.py reads this page, so it is also the video's source of truth for order and shots.
"""
import html, json, os
from pathlib import Path
demo = Path(os.environ.get("DEMO", "."))
title = os.environ.get("DEMO_TITLE", "Demo review")
m = json.loads((demo / "manifest.json").read_text())
ev = json.loads((demo / "evidence.json").read_text()) if (demo / "evidence.json").exists() else None
ev_steps = {s["id"]: s for s in ev["steps"]} if ev else {}


def evidence_block(sid):
    e = ev_steps.get(sid)
    if not e:
        return ""
    rows = []
    for sh in e["shots"]:
        p = sh["provenance"] or {}
        src = {"terminal": f'{p.get("source")} · lines {(p.get("source_lines") or ["?"])[0]}–{(p.get("source_lines") or ["?"])[-1]}',
               "web": p.get("final_url") or p.get("url") or "", "card": f'card {p.get("source")}'}.get(p.get("kind"), "no provenance")
        rows.append(f'<tr><td>{html.escape(sh["path"].split("/")[-1])}</td><td>{html.escape(src)}</td>'
                    f'<td><code>{sh["sha256"][:12]}</code></td><td>{html.escape(p.get("taken_at", ""))}</td></tr>')
    cmds = "".join(f"<code>{html.escape(c)}</code><br>" for c in e["commands"]) or "<i>no commands (card or UI step)</i>"
    warn = "".join(f'<p class="warn">⚠ {html.escape(w)}</p>' for w in e["warnings"])
    state = f'{len(e["warnings"])} warning(s)' if e["warnings"] else "clean"
    return (f'<details class="evidence"><summary>Evidence · {len(e["files"])} files · {state}</summary>{warn}'
            f'<div class="cmds">{cmds}</div><table><tr><th>shot</th><th>made from</th><th>sha256</th><th>taken</th></tr>'
            f'{"".join(rows)}</table></details>')

total = sum(s["duration_s"] for s in m["steps"])
parts = []
for s in m["steps"]:
    d = demo / "steps" / s["id"]
    text = (d / "narration.txt").read_text().strip()
    paths = [x["path"] if isinstance(x, dict) else x for x in s["shots"]]
    shots = "".join(f'<a href="{html.escape(p)}" target="_blank"><img src="{html.escape(p)}" '
                    f'alt="{html.escape(s["id"])} shot {i}" loading="lazy"></a>'
                    for i, p in enumerate(paths, 1))
    note = (d / "note.txt").read_text().strip() if (d / "note.txt").exists() else ""
    note = f'<p class="note">{html.escape(note)}</p>' if note else ""
    paras = "".join(f"<p>{html.escape(x)}</p>" for x in text.split("\n\n"))
    parts.append(f'''<section id="{s["id"]}">
<h2><span class="id">{s["id"]}</span> {html.escape(s["title"])}</h2>
<div class="meta">{s["duration_s"]:.1f} s · {len(text.split())} words · {len(paths)} shot(s)</div>
{note}<audio controls preload="none" src="{html.escape(s["audio"])}"></audio>
<div class="narr">{paras}</div>
<div class="shots">{shots}</div>{evidence_block(s["id"])}</section>''')
(demo / "review.html").write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title>
<style>
:root {{ --bg:#0f1419; --fg:#d7dae0; --dim:#8a92a1; --accent:#7fd1b9; --card:#161c24; --warn:#ffd666; }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:16px/1.55 system-ui, sans-serif; }}
main {{ max-width:1200px; margin:0 auto; padding:24px 16px 64px; }}
h1 {{ margin:0 0 4px; }} .sub {{ color:var(--dim); margin-bottom:24px; }}
nav a {{ color:var(--accent); margin-right:10px; font-size:14px; text-decoration:none; }}
section {{ background:var(--card); border-radius:10px; padding:18px 20px; margin:22px 0; }}
h2 {{ margin:0; font-size:20px; }} .id {{ color:var(--accent); font-family:monospace; margin-right:6px; }}
.meta {{ color:var(--dim); font-size:14px; margin:4px 0 10px; }}
.note {{ color:var(--warn); font-size:14px; margin:6px 0; }}
audio {{ width:100%; margin:6px 0 10px; }}
.narr p {{ margin:0 0 8px; max-width:80ch; }}
.shots {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(360px,1fr)); gap:10px; margin-top:12px; }}
.shots img {{ width:100%; display:block; border-radius:6px; border:1px solid #2a3240; }}
.evidence {{ margin-top:12px; font-size:13px; color:var(--dim); }} .evidence summary {{ cursor:pointer; color:var(--accent); }}
.evidence table {{ border-collapse:collapse; margin-top:8px; width:100%; }} .evidence td, .evidence th {{ text-align:left; padding:3px 8px; border-bottom:1px solid #2a3240; }}
.evidence .cmds {{ margin:8px 0; }} .evidence code {{ color:var(--fg); }} .warn {{ color:var(--warn); margin:4px 0; }}
.eid {{ font-family:monospace; color:var(--accent); }}
</style></head><body><main>
<h1>{html.escape(title)}</h1>
<div class="sub">{len(m["steps"])} steps · total {total:.1f} s ({int(total//60)} min {total%60:.0f} s) · deviations in RUNLOG.md</div>
{f'<div class="sub">Evidence <span class="eid">sha256:{ev["evidence_id"][:16]}…</span> · {ev["files"]} files · {ev["warnings"]} warning(s) · evidence.md</div>' if ev else ""}
<nav>{"".join(f'<a href="#{s["id"]}">{s["id"]}</a>' for s in m["steps"])}</nav>
{"".join(parts)}
</main></body></html>
''')
print(demo / "review.html")

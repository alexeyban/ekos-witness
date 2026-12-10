#!/usr/bin/env python3
"""Rebuild $DEMO/manifest.json from $DEMO/steps/*/ (title.txt, shots.txt, narration.wav).

shots.txt lists the step's PNGs in viewing order, one per line, optionally with a weight
(`shot-2.png 2`); a step's shots share its audio, evenly unless weighted.
"""
import json, os, subprocess
from pathlib import Path
demo = Path(os.environ.get("DEMO", "."))
steps = []
for d in sorted((demo / "steps").iterdir()):
    wav = d / "narration.wav"
    if not (d / "shots.txt").exists() or not wav.exists():
        continue
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", str(wav)]).strip())
    shots = []
    for line in (d / "shots.txt").read_text().splitlines():
        parts = line.split()
        if not parts:
            continue
        entry = f"steps/{d.name}/{parts[0]}"
        shots.append({"path": entry, "weight": float(parts[1])} if len(parts) > 1 else entry)
    steps.append({"id": d.name, "title": (d / "title.txt").read_text().strip(),
                  "audio": f"steps/{d.name}/narration.wav", "duration_s": round(dur, 1), "shots": shots})
(demo / "manifest.json").write_text(json.dumps({"steps": steps}, indent=2) + "\n")
total = sum(s["duration_s"] for s in steps)
print(f"{len(steps)} steps, total {total:.1f} s ({int(total // 60)}m{total % 60:04.1f}s)")

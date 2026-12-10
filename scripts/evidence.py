#!/usr/bin/env python3
"""Evidence manifest: what every step of the video was made from, with SHA-256 hashes.

    evidence.py              write $DEMO/evidence.json + evidence.md (needs manifest.json)
    evidence.py --verify     recompute and compare with evidence.json; exit 1 if anything changed
    evidence.py --pack OUT   also write a .tar.gz of every file the manifest lists (to publish with the video)

Per step it records the commands as run (cmd.sh), every captured output (output*.txt, attempt*/),
the narration text and audio, and every shot with its provenance sidecar (<shot>.evidence.json,
written by term_shot.py / web_shot.py). It then checks, and reports as warnings:
  - a shot without provenance (not made by the bundled shot scripts),
  - a shot or its source output changed after the shot was taken,
  - a shot made from another step's output (one step = one run),
  - a number written in digits in narration.txt that none of the step's outputs (or its card) contains.
The evidence id is the SHA-256 of all (path, hash) pairs; make_video.py writes it into the MP4's
metadata, so a published video points at exactly one set of files.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provenance import now, sha256  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
NAME = "EKOS Witness"


def version() -> str:
    v = (SKILL / "VERSION").read_text().strip() if (SKILL / "VERSION").exists() else "dev"
    try:
        g = subprocess.run(["git", "-C", str(SKILL), "describe", "--always", "--dirty"],
                           capture_output=True, text=True, timeout=5)
        if g.returncode == 0 and g.stdout.strip():
            v += f" ({g.stdout.strip()})"
    except (OSError, subprocess.SubprocessError):
        pass
    return v


def tool_version(cmd) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.splitlines()[0].strip()
    except (OSError, subprocess.SubprocessError, IndexError):
        return "unknown"


def file_entry(demo: Path, p: Path, role: str) -> dict:
    return {"path": str(p.resolve().relative_to(demo)), "role": role, "bytes": p.stat().st_size, "sha256": sha256(p)}


NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?(?![\w])")


def numbers_missing(narration: str, outputs: str) -> list[str]:
    """Digits in the narration that appear in none of the step's outputs (commas ignored)."""
    flat = outputs.replace(",", "")
    miss = []
    for n in NUM.findall(narration):
        bare = n.replace(",", "")
        if n not in outputs and bare not in flat and n not in miss:
            miss.append(n)
    return miss


def step_record(demo: Path, step: dict) -> dict:
    d = demo / "steps" / step["id"]
    files, warnings, shots = [], [], []
    for name, role in (("title.txt", "title"), ("cmd.sh", "commands"), ("narration.txt", "narration"),
                       ("narration.wav", "audio"), ("note.txt", "note")):
        if (d / name).exists():
            files.append(file_entry(demo, d / name, role))
    outputs = sorted(d.glob("output*.txt")) + sorted(d.glob("attempt*/**/*.txt"))
    for p in outputs:
        files.append(file_entry(demo, p, "output"))
    out_text = "\n".join(p.read_text(errors="replace") for p in outputs)

    for s in step["shots"]:
        path = demo / (s["path"] if isinstance(s, dict) else s)
        entry = file_entry(demo, path, "shot")
        files.append(entry)
        side = Path(f"{path}.evidence.json")
        prov = None
        if side.exists():
            files.append(file_entry(demo, side, "provenance"))
            prov = json.loads(side.read_text())
            if prov.get("shot_sha256") != entry["sha256"]:
                warnings.append(f"{path.name}: changed after it was taken")
            src = prov.get("source")
            if src and prov.get("source_sha256"):
                sp = Path(src) if Path(src).is_absolute() else demo / src
                if not sp.exists():
                    warnings.append(f"{path.name}: its source {src} is gone")
                else:
                    sp_rel = str(sp.resolve().relative_to(demo)) if demo in sp.resolve().parents else str(sp)
                    if sp_rel not in {f["path"] for f in files}:
                        files.append({**file_entry(demo, sp, "source"), "path": sp_rel} if demo in sp.resolve().parents
                                     else {"path": sp_rel, "role": "source", "bytes": sp.stat().st_size, "sha256": sha256(sp)})
                    if sha256(sp) != prov["source_sha256"]:
                        warnings.append(f"{path.name}: source {src} changed after the shot")
                    if prov.get("kind") == "terminal" and sp.resolve().parent != d.resolve() \
                            and d.resolve() not in sp.resolve().parents:
                        warnings.append(f"{path.name}: made from another step's output ({src})")
        else:
            warnings.append(f"{path.name}: no provenance (not made by term_shot/web_shot)")
        shots.append({"path": entry["path"], "sha256": entry["sha256"], "provenance": prov})

    commands = []
    if (d / "cmd.sh").exists():
        commands = [l for l in (d / "cmd.sh").read_text().splitlines() if l.strip()]
    cards = [demo / (sh["provenance"] or {}).get("source", "") for sh in shots
             if (sh["provenance"] or {}).get("kind") == "card"]
    out_text += "\n".join(re.sub(r"<[^>]+>", " ", c.read_text(errors="replace")) for c in cards if c.is_file())
    if (d / "narration.txt").exists() and out_text.strip():
        miss = numbers_missing((d / "narration.txt").read_text(), out_text)
        if miss:
            warnings.append("narration says " + ", ".join(miss) + " — not found in this step's outputs")
    return {"id": step["id"], "title": step.get("title", ""), "commands": commands,
            "shots": shots, "files": files, "warnings": warnings}


def evidence_id(steps) -> str:
    pairs = sorted((f["path"], f["sha256"]) for s in steps for f in s["files"])
    return hashlib.sha256(json.dumps(pairs).encode()).hexdigest()


def build(demo: Path) -> dict:
    m = json.loads((demo / "manifest.json").read_text())
    steps = [step_record(demo, s) for s in m["steps"]]
    try:
        import brand
        b = brand.config()
    except Exception:  # noqa: BLE001 — evidence must not fail on a brand problem
        b = {}
    return {
        "witness": {"name": NAME, "version": version()},
        "generated_at": now(),
        "demo": {"title": os.environ.get("DEMO_TITLE", demo.name), "folder": demo.name},
        "environment": {"os": platform.platform(), "python": platform.python_version(),
                        "ffmpeg": tool_version(["ffmpeg", "-version"]),
                        "voice": os.environ.get("VOICE", b.get("voice", "")), "brand": b.get("name", "")},
        "evidence_id": evidence_id(steps),
        "files": sum(len(s["files"]) for s in steps),
        "warnings": sum(len(s["warnings"]) for s in steps),
        "steps": steps,
    }


def markdown(ev: dict) -> str:
    out = [f"# Evidence — {ev['demo']['title']}", "",
           f"Evidence id: `sha256:{ev['evidence_id']}`  ",
           f"Made with {ev['witness']['name']} {ev['witness']['version']} at {ev['generated_at']}  ",
           f"{ev['environment']['os']} · Python {ev['environment']['python']} · {ev['environment']['ffmpeg']}  ",
           f"{ev['files']} files, {ev['warnings']} warning(s)", ""]
    for s in ev["steps"]:
        out += [f"## {s['id']} — {s['title']}", ""]
        if s["commands"]:
            out += ["Commands as run:", "", "```", *s["commands"], "```", ""]
        for sh in s["shots"]:
            p = sh["provenance"] or {}
            what = {"terminal": f"output `{p.get('source')}` (lines {_span(p.get('source_lines'))})",
                    "web": f"{p.get('final_url') or p.get('url')}", "card": f"card `{p.get('source')}`"}.get(
                p.get("kind"), "no provenance")
            out.append(f"- `{sh['path']}` `{sh['sha256'][:12]}` ← {what}, {p.get('taken_at', '')}")
        for w in s["warnings"]:
            out.append(f"- ⚠ {w}")
        out.append("")
    out += ["Verify: `witness evidence --verify` in the demo folder recomputes every hash."]
    return "\n".join(out) + "\n"


def _span(lines):
    return f"{lines[0]}–{lines[-1]}" if lines else "?"


def check(demo: Path):
    """(evidence_id or None, [problems]) — used by make_video.py before muxing."""
    f = demo / "evidence.json"
    if not f.exists():
        return None, ["no evidence.json (run: witness review)"]
    old = json.loads(f.read_text())
    try:
        new = build(demo)
    except FileNotFoundError as e:
        return old.get("evidence_id"), [f"missing file: {e.filename}"]
    if new["evidence_id"] == old["evidence_id"]:
        return old["evidence_id"], []
    a = {f["path"]: f["sha256"] for s in old["steps"] for f in s["files"]}
    b = {f["path"]: f["sha256"] for s in new["steps"] for f in s["files"]}
    probs = [f"changed: {p}" for p in a if p in b and a[p] != b[p]]
    probs += [f"missing: {p}" for p in a if p not in b] + [f"new: {p}" for p in b if p not in a]
    return old["evidence_id"], probs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--pack", metavar="OUT.tar.gz")
    a = ap.parse_args()
    demo = Path(os.environ.get("DEMO", ".")).resolve()
    if a.verify:
        eid, probs = check(demo)
        for p in probs:
            print(" ", p)
        print(f"evidence sha256:{eid} — " + ("verified" if not probs else f"{len(probs)} difference(s)"))
        sys.exit(1 if probs else 0)
    ev = build(demo)
    (demo / "evidence.json").write_text(json.dumps(ev, indent=2, ensure_ascii=False) + "\n")
    (demo / "evidence.md").write_text(markdown(ev))
    print(f"evidence sha256:{ev['evidence_id'][:16]}…  {ev['files']} files, {ev['warnings']} warning(s)")
    for s in ev["steps"]:
        for w in s["warnings"]:
            print(f"  ⚠ {s['id']}: {w}")
    if a.pack:
        with tarfile.open(a.pack, "w:gz") as t:
            for name in ("evidence.json", "evidence.md", "manifest.json", "RUNLOG.md"):
                if (demo / name).exists():
                    t.add(demo / name, arcname=name)
            for s in ev["steps"]:
                for f in s["files"]:
                    t.add(demo / f["path"], arcname=f["path"])
        print(f"evidence bundle: {a.pack}")


if __name__ == "__main__":
    main()

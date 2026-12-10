"""Provenance sidecars: every shot gets <shot>.png.evidence.json saying what it was made from.

term_shot.py writes the captured output file and its SHA-256, the command as typed and the lines shown;
web_shot.py the URL asked for, the URL the browser ended on and the clicks; a card its HTML source.
evidence.py collects these into $DEMO/evidence.json.
"""
import datetime as _dt
import hashlib
import json
import os
from pathlib import Path


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rel(path) -> str:
    """A path relative to $DEMO when it is inside it (so the demo folder can move)."""
    p = Path(path).resolve()
    demo = Path(os.environ.get("DEMO", ".")).resolve()
    try:
        return str(p.relative_to(demo))
    except ValueError:
        return str(p)


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def sidecar(png, **data) -> Path:
    """Write <png>.evidence.json next to a shot; returns its path."""
    out = Path(f"{png}.evidence.json")
    record = {"shot": rel(png), "shot_sha256": sha256(png), "taken_at": now(), **data}
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    return out

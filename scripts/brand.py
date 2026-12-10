#!/usr/bin/env python3
"""Brand presets: everything product-specific lives outside the scripts.

A brand is a folder with any of these files (all optional):

    brand.json            colours, labels, mascot (merged key by key)
    spoken.tsv            "spoken form<TAB>written form" — TTS spellings turned back for subtitles
    pronunciations.json   {"Word": "misaki phonemes"} for Kokoro
    aliases.json          {"whisper-spelling": "word"} for animation cues
    brand.css             CSS appended to the animation stylesheet (palette, fonts)
    thumbnail.html        thumbnail template

Layers, later wins:  brands/default  →  brands/$BRAND  →  $DEMO/brand/
$BRAND is a name under brands/ or a path to a folder. Nothing in scripts/ names a product.

    python3 brand.py            # print the merged brand (for doctor / debugging)
"""
import json
import os
import re
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def layers() -> list[Path]:
    out = [SKILL / "brands" / "default"]
    b = os.environ.get("BRAND", "").strip()
    if b:
        p = Path(b).expanduser()
        p = p if p.is_dir() else SKILL / "brands" / b
        if not p.is_dir():
            raise SystemExit(f"BRAND={b}: no folder {p}")
        if p.resolve() != out[0].resolve():
            out.append(p)
    demo = os.environ.get("DEMO")
    if demo and (Path(demo) / "brand").is_dir():
        out.append(Path(demo) / "brand")
    return out


def _json(name: str) -> dict:
    merged: dict = {}
    for d in layers():
        f = d / name
        if f.exists():
            data = {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if not k.startswith("_")}
            for k, v in data.items():
                if isinstance(v, dict) and isinstance(merged.get(k), dict):
                    merged[k] = {**merged[k], **v}
                else:
                    merged[k] = v
    return merged


def config() -> dict:
    return _json("brand.json")


def pronunciations() -> dict:
    return _json("pronunciations.json")


def aliases() -> dict:
    return {k.lower(): v.lower() for k, v in _json("aliases.json").items()}


def spoken() -> list[tuple[str, str]]:
    """[(regex, written)] — longest spoken form first, so "U U I D" wins over "I D"."""
    pairs: dict[str, str] = {}
    for d in layers():
        f = d / "spoken.tsv"
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#") or "\t" not in line:
                continue
            said, written = line.split("\t", 1)
            pairs[said.strip()] = written.strip()
    ordered = sorted(pairs.items(), key=lambda kv: -len(kv[0]))
    return [(rf"\b{re.escape(s)}\b", w) for s, w in ordered]


def css() -> str:
    return "\n".join((d / "brand.css").read_text(encoding="utf-8")
                     for d in layers() if (d / "brand.css").exists())


def file(name: str) -> Path | None:
    """The topmost layer's copy of a file (e.g. thumbnail.html)."""
    for d in reversed(layers()):
        if (d / name).exists():
            return d / name
    return None


if __name__ == "__main__":
    print("layers:", *[str(p) for p in layers()], sep="\n  ")
    print(json.dumps(config(), indent=2))
    print(f"{len(spoken())} spoken pairs, {len(pronunciations())} pronunciations, {len(aliases())} aliases")

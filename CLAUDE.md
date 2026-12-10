# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

EKOS Witness (`ekos-witness`, version in `VERSION`) is both a **Claude skill** (`SKILL.md` is the skill entry point; its YAML frontmatter `name`/`description` controls triggering, so keep it valid) and a set of **plain scripts** behind the `bin/witness` CLI and a Docker image. It turns a recorded software demo (real commands, real output, real screenshots) into a narrated 1080p MP4, optionally with an animated explainer cut, plus an **evidence manifest** that makes every shot auditable (SHA-256 provenance, evidence id stamped into the MP4).

`SKILL.md` is the runtime workflow for an agent recording a demo; `references/*.md` (animation style, publishing kit, lessons/traps) are loaded on demand from it. `README.md` is the human-facing doc; `TESTPLAN.md` is the end-to-end verification plan and `TEST-REPORT.md` the last run of it. Changes to behaviour usually need matching updates in SKILL.md, README.md and the `bin/witness` help header (its comment block is printed by `witness help` via a `sed` line range, so keep that range in sync).

The project was previously called `narrated-demo-video` (CLI `vac`, env `VAC_*`, `/opt/vac`); old demos and notes may use those names.

## Commands

There is no unit-test suite, linter config or build step. Verification is end-to-end (see `TESTPLAN.md`):

```bash
./setup.sh [--anim] [--qwen] [--offline-fonts] [--with-deps] [--no-tts]   # installs into $WITNESS_HOME, writes config.env
./doctor.sh [--voice]                                                      # what's missing; --voice measures words per minute
./examples/hello-cli/record.sh /tmp/hello                                  # smallest complete demo (smoke test)
DEMO=/tmp/hello bin/witness build --name hello-cli                         # → /tmp/hello/video/hello-cli.mp4
DEMO=/tmp/hello bin/witness build --only 01-table --force                  # rebuild one step's segment
DEMO=/tmp/hello bin/witness evidence --verify                              # files unchanged since evidence.json?
DEMO=/tmp/hello bin/witness brand                                          # print merged brand config
docker build -t ekos-witness --build-arg WITH_ANIM=0 .                     # render-only image (~3.5 GB; ~5.9 GB with anim)
```

Static checks used by the test plan: `bash -n` on `*.sh` and `bin/witness`, `python3 -m py_compile` on `*.py`, and `grep -rniE "ekos|/mnt/|/home/" scripts bin setup.sh doctor.sh Dockerfile` must only hit the product name and the `I.ekos = I.mascot` back-compat line. Spot-check output frames with `ffmpeg -ss T -i video.mp4 -frames:v 1 x.png` and Read the PNG — an exit code of 0 is not a pass for video output.

## Architecture

**Data model is the filesystem.** Everything operates on `$DEMO` (env var, default cwd). A demo is `steps/NN-slug/` folders, each holding `cmd.sh`, `output*.txt`, `shot-N.png` (+ `shot-N.png.evidence.json` sidecar), `shots.txt` (shot order), `title.txt`, `narration.txt`, `narration.wav`, optional `note.txt`. Step order = sorted folder names.

**Pipeline:**
1. `scripts/run.sh` — runs a command under `script` (pty, keeps ANSI), tees output, appends the command to the step's `cmd.sh` (the honest record). Runs on the host, never in Docker.
2. `scripts/term_shot.py` / `scripts/web_shot.py` — Playwright/Chromium render terminal output (via ansi2html) or web pages to 1920×1080 PNGs, and write a provenance sidecar per shot via `scripts/provenance.py` (source output + hash, command as typed, URL/clicks, or card HTML). `web_shot.py` uses a persistent profile in `$DEMO/.browser-profile`.
3. `scripts/narrate.sh` — `narration.txt` → `narration.wav`. Engine chosen by `$VOICE` (`kokoro:*` → `tts/kokoro_tts.py`, `qwen3:*` → `tts/qwen3_tts.py`, else Piper CLI) or overridden by `$TTS`; each engine has its own venv Python (`$KOKORO_PYTHON`, `$QWEN_TTS_PYTHON`). A demo must keep one voice throughout.
4. `witness review` = `manifest.py` → `manifest.json`, `evidence.py` → `evidence.json` + `evidence.md` (hashes, warnings, evidence id), `review.py` → `review.html` (with a per-step Evidence block).
5. `scripts/make_video.py` — **parses `review.html`** (not the steps folder) as the source of truth for order/content; per step builds a cached segment in `video/segments/` (WAV length + HEAD 0.6 s / TAIL 0.9 s sets duration; shots split time evenly with eased zoom/pan, 0.6 s xfades, title strip 0.5–4.8 s), concatenates, generates `.srt` from narration text with spoken spellings reversed via `spoken.tsv`, and stamps the evidence id into the MP4 metadata (warning if files changed since `evidence.json`).

**Evidence (`scripts/evidence.py`):** warns on a shot without provenance, a shot/output changed after the shot was taken, a shot made from another step's output, and a digit-written number in a narration that no output of the step contains (numbers spelled in words are not checked). `--verify` recomputes; `--pack OUT` (`witness pack`) bundles every listed file for publishing.

**Animated cut (`scripts/anim/`):** `witness anim init` **copies** `lib/`, `render.py`, `make_video_anim.py`, `ocr_lines.py`, `timing/` into `$DEMO/anim/` — edits to `scripts/anim/` don't reach already-initialised demos. Scenes are HTML (`anim/scenes/<step-id>.html`) driven by a deterministic `render(t)` engine (`lib/engine.js`, `lib/screen.js`, `lib/icons.js`), cued to Whisper word timestamps (`timing/run.sh`), rendered frame-by-frame by `render.py` (`--check` for layout issues and unmatched cues, `--frames-at` for stills). `make_video_anim.py` must keep the same segment timing as `make_video.py` so chapters/subtitles line up. Style rules: `references/animation-style.md`.

**Brands (`scripts/brand.py`):** nothing in `scripts/` may name a demoed product. Product colours, step label, mascot, voice, TTS spellings (`spoken.tsv`), Kokoro phonemes (`pronunciations.json`), Whisper aliases (`aliases.json`), `brand.css`, `thumbnail.html` live in brand folders merged `brands/default` → `brands/$BRAND` → `$DEMO/brand` (JSON merged key by key, one level deep; keys starting with `_` ignored). `brands/ekos` is the worked example. Add to `brands/default` only what any demo needs.

**Config/paths:** `setup.sh` installs venvs (Playwright, Kokoro, optional Whisper/Qwen) under `$WITNESS_HOME` (default `~/.local/share/ekos-witness`) and writes `config.env` (gitignored) which `bin/witness` and `narrate.sh` source. `setup.sh --offline-fonts` rewrites the tracked `scripts/anim/lib/fonts.css` (don't commit that change). `bin/witness` uses `$WITNESS_HOME/venv/bin/python` for Playwright scripts and system `python3` for stdlib-only ones (`brand.py`, `manifest.py`, `evidence.py`, `provenance.py`, `review.py`, `make_video.py`) — keep those stdlib-only. Python 3.10–3.12.

**Docker:** the image only renders (narrate, shots of web UIs with `--network host`, review, build, anim); capture stays on the host. Weights are baked in (`HF_HUB_OFFLINE=1`) so `--network none` works, and runs are expected as non-root (`-u $(id -u):$(id -g) -e HOME=/tmp`). Keep recursive `chmod` in the same layer that creates the files — a later-layer `chmod -R` duplicates the whole tree into the image.

## Honesty rules (product invariant)

The whole kit exists to produce trustworthy demos; don't add features that undermine this: every shot comes from a real run; every narrated number appears on screen in that step; deviations/re-takes go in `RUNLOG.md` / `note.txt`; one step = one run (re-take forward, never patch the middle); evidence warnings are fixed or explained before building; if the demoed product's code is broken, stop and ask rather than edit it.

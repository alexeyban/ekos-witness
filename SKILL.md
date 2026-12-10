---
name: ekos-witness
description: EKOS Witness — record an honest, narrated, screenshot-based demo video of software actually running, with an evidence manifest (SHA-256 provenance for every shot) — capture real command output and web UIs step by step, render 1920x1080 terminal/browser screenshots, write spoken narration and synthesize it with a local TTS (Kokoro by default), assemble a review page, then build an MP4 with Ken Burns motion, step titles, crossfades and subtitles, plus YouTube/LinkedIn/X descriptions with chapters and a thumbnail. Use this whenever the user wants a product demo, walkthrough, screencast, explainer or "recording" of a CLI tool, data pipeline, dev stack or web console, hands you a demo runbook/scenario to execute, asks to turn steps or screenshots into a video, wants narration/voice-over for a technical walkthrough, or asks for video descriptions, chapters or a thumbnail for such a demo — even if they never say "skill" or name these tools.
---

# EKOS Witness — demo videos you can audit

A demo video here is a sequence of **steps**. Each step is one thing that really happened:
the exact commands run, their real output, 1–7 screenshots of it, ~1 minute of narration
written from that output, and its audio. Nothing is staged: the value of the video is that a
viewer can trust every number on screen. Everything else in this skill follows from that.
The **evidence manifest** makes that checkable: every shot carries a record of what it was made
from (command, output file, URL) with SHA-256 hashes, and the video's metadata names the evidence id.

```
$DEMO/
  brand/           optional per-demo overrides (spoken.tsv, pronunciations.json, brand.json …)
  steps/NN-slug/   cmd.sh  output*.txt  shot-N.png  shots.txt  title.txt
                   narration.txt  narration.wav  [note.txt]  [attemptN/]
  tools → this skill's scripts/        manifest.json   review.html   RUNLOG.md
  video/  segments/  <name>.mp4  <name>.srt  thumbnail.png  descriptions.md
```

## Setup and the `witness` command

First time on a machine: `./setup.sh` (add `--anim` for the animated cut), then `./doctor.sh`; it
says what is missing. `bin/witness` wraps every script below (`witness new DIR`, `witness run`, `witness term-shot`,
`witness narrate`, `witness review`, `witness build`, `witness anim …`; `witness help`). The same commands run in the
Docker image on a mounted demo folder; capture (`witness run`) stays on the host, beside the software.

## Brands: product-specific words and looks

Nothing in `scripts/` names a product. Colours, the step label, the mascot's label, TTS spellings
for subtitles, pronunciations and Whisper aliases live in brand folders, merged in this order:
`brands/default/` → `brands/$BRAND/` → `$DEMO/brand/` (see `scripts/brand.py`; `witness brand` prints
the result). Put a demo's own spellings in `$DEMO/brand/spoken.tsv` (`spoken form<TAB>written`)
and its names in `$DEMO/brand/pronunciations.json`; add to `brands/default/` only what any demo
would need.

## Bundled scripts (`scripts/`, run them; don't rewrite them)

| Script | Does |
|---|---|
| `run.sh STEP OUT 'cmd'` | runs a command in a pty (keeps ANSI colours), tees to `STEP/OUT`, appends it to `STEP/cmd.sh` |
| `term_shot.py OUT.txt "cmd as typed" PREFIX [--hl 3-5] [--lines a-b] [--lh 1.3] [--user u@h --cwd ~/p]` | dark terminal PNGs, 1920x1080; auto-fits wide output (narrow font, never < 20 px), splits long output at blank lines, highlights lines; `--card body.html --card-out x.png` for title/closing cards |
| `web_shot.py URL OUT.png [--zoom 1.7] [--center TEXT] [--click TEXT]` | browser shots in a persistent profile (`$DEMO/.browser-profile`, so a login survives); also importable (`browser()`, `shot()`) for scripted flows |
| `extras/dagster_run_shots.py RUN_ID DIR --url … --logs step:…` | Dagster run page: graph, filtered logs, end of log (deterministic) |
| `narrate.sh STEP` | `narration.txt` → `narration.wav`; prints words, seconds and wpm |
| `manifest.py` / `review.py` | rebuild `manifest.json` from `steps/*` and `review.html` (shots, narration, audio player, per-step `note.txt`, evidence) |
| `evidence.py [--verify] [--pack OUT.tar.gz]` | `evidence.json` + `evidence.md`: per step the commands, outputs, shots and their provenance with SHA-256; warnings; the evidence id. `--verify` recomputes, `--pack` bundles the files to publish |
| `make_video.py [--name x] [--burn-subs] [--only id,id] [--force]` | reads `review.html` → per-step MP4 segments (eased 4% zoom/pan, 0.6 s crossfades, step title, fades) → one MP4 + `.srt` (soft track) |

All take `DEMO=<demo dir>` from the environment. Dependencies (installed by `setup.sh` into
`$WITNESS_HOME`, default `~/.local/share/ekos-witness`, paths written to `config.env`): ffmpeg/ffprobe
(zoompan, xfade, drawtext; libass for burned subs), a venv with `playwright ansi2html` + Chromium,
Kokoro-82M in its own venv (`$KOKORO_PYTHON`; weights `hexgrad/Kokoro-82M` cached on first use) with
espeak-ng, DejaVu + Ubuntu Mono fonts; for the animated cut Whisper and tesseract.

## Workflow

### 1. Pre-flight and a clean start
Check tools, free RAM, disk, and the services the demo needs; write results to `RUNLOG.md`.
If the demo "starts from nothing" and that means wiping state (`docker compose down -v`, an
empty project dir), **look at what is there first** — volumes are often shared with other work.
If anything else is in them, stop and ask; back up (`pg_dumpall`, `tar` the volume) before
removing. Measure the TTS voice once (`narrate.sh` on a test paragraph): its words-per-minute
decides how long narrations must be — word-count rules in a runbook are only a proxy for
duration.

### 2. One step at a time: run → capture → shoot → narrate
For each step: `mkdir steps/NN-slug`, write `title.txt`, run every command through `run.sh`
(so `cmd.sh` is the true record), render shots with `term_shot.py`/`web_shot.py`, list them in
`shots.txt`, **look at every shot** (Read the PNG) before moving on, then write `narration.txt`
from the captured output only and run `narrate.sh`. Adjust text until the duration is in range.

- The prompt line of a terminal shot is the command **as typed**, never a shortened one. If a
  command is too long, run a shorter real command.
- Use `--lines` to show part of a long output only when the rest was shown already; otherwise
  let `term_shot.py` split it.
- Prefer one dense real view over several near-identical ones; ~4–8 s per shot is the floor.

### 3. When something fails
Capture the failure (keep it: `output-first-attempt.txt`, `attemptN/`), find the cause, fix it
**in the demo's own config/data** if that is where it lies, re-run, and log it in `RUNLOG.md`
with timestamps. If the cause is in the product's code, **stop and tell the user** — what broke,
the evidence, the fix options — and let them decide (fix the code, work around visibly, or keep
the failure as the honest content). A demo that silently works around a bug is a fake demo.

### 4. Keep each step from one run
Never mix shots from different runs inside one step, and never let a later step sit on state a
re-take changed. If an early step must be redone, re-record **from that step to the end** in one
pass: tag/archive the old take (`archive-takeN/`, git tags), reset the system to the state before
that step, verify a green baseline, then record forward. Say in `note.txt` what a reader of the
review page should know (a crop, a re-take, a known oddity).

### 5. Review page, evidence, then video
`witness review` (manifest → evidence → review page), open `review.html`, read every narration once
more against its shots, and open each step's Evidence block. **Every warning is either fixed or
explained in `note.txt` and RUNLOG.md** before the video is built: a shot without provenance (made
outside `term_shot.py`/`web_shot.py`), a shot or output edited after the shot, a shot made from
another step's output, a number in the narration that no output of the step contains (narration in
words is not checked — keep numbers exact by hand). Every shot must come from the bundled shot
scripts so it gets its `<shot>.evidence.json`; if you crop or scale a shot, keep the original and say
so in `note.txt`. `make_video.py` stamps the evidence id into the MP4 and warns if any file changed
after `evidence.json` was written — then run `witness review` again. Then `make_video.py`; spot-check frames (`ffmpeg -ss T -i v.mp4 -frames:v 1 x.png`) at a
title, a crossfade and the end of a pan, and check that the subtitles read naturally.

### 5b. Animated cut (when asked for animation, or for a non-technical audience)
Same steps, audio and chapters, but each step becomes an HTML scene rendered frame by frame and
cued to the narration's words: typed questions, camera moves, spotlights, stickers, counters, a
brand mascot. Style, setup and rules: `references/animation-style.md`; engine: `scripts/anim/`;
example scenes: `examples/*/anim-scenes/`. Output `video/<name>-animated.mp4`; originals stay untouched.

### 6. Publishing kit (when asked)
See `references/publishing.md`: descriptions with chapters computed from segment durations,
platform length limits, and the thumbnail template (`thumbnail.html` of the brand; `brands/default/`).

## Narration

Voice: the brand's `voice` (default Kokoro `kokoro:am_michael`; `narrate.sh` prints the voice it used);
~4 s per narration on a CPU, ~145 wpm. Do not switch voices within a demo; if a step was made with another voice,
synthesize every step again. Other engines by `$VOICE`: `qwen3:0.6B:Ryan` / `qwen3:1.7B:Ryan` (Qwen3-TTS, minutes
per step on CPU), or a Piper voice name such as `en_US-ryan-high`.
Pronunciation: product names and acronyms Kokoro would spell out or guess (Trino → "tree-no") go in
the brand's `pronunciations.json` (usually `$DEMO/brand/`) as misaki phonemes (`"Trino": "tɹˈinO"`,
`"Talend's": "tˈælɛndz"`); the wrapper turns them
into inline `[word](/phonemes/)` markup, so narration.txt and the subtitles keep the plain word. Check a word
before synthesizing: `$KOKORO_PYTHON scripts/tts/kokoro_tts.py --show "text"`. Only Piper needs spelled-out
forms like "E R P" in the text; for Kokoro write the word and add it to the list if it is mispronounced.


Spoken English for a TTS voice: second person or "we", no markdown, code or URLs. Spell out
what TTS mangles (`SQL` → "sequel", `dbt` → "D B T", `S3` → "S three", `UUID` → "U U I D",
`SHA-256` → "S H A two five six") — `make_video.py` reverses these for subtitles; add new pairs
to the brand's `spoken.tsv` (usually `$DEMO/brand/spoken.tsv`). Every number spoken must be on screen in that step, exact (say "fifty one
thousand eight hundred and five", not "about fifty thousand") or left out. Use "generated",
"proposed", "reconciled", "passed" only where the output says so; say plainly what failed or is
still open. No marketing claims (production use, scale, price) the run did not show. Target
50–70 s per step; the title step announces the structure, the last step recaps with the real
numbers and what is open.

## The honesty rules, in one place
1. Every shot shows real output from this run; every narrated number comes from that step.
2. Deviations, failures, fixes, crops, re-takes → `RUNLOG.md` (and `note.txt` when visible).
3. Product code needs changing → stop and ask; don't edit it unasked.
4. One step = one run. Re-take forward, never patch the middle.
5. Evidence is clean or explained: `witness evidence --verify` passes on the files the video was built
   from; publish the bundle (`witness pack`) or at least the evidence id with the video.

Read `references/lessons.md` before starting: it lists the traps that cost hours last time
(pagers in a pty, UIs that remember toggles, schedulers that pre-empt your step, narrow web
layouts, TTS speed, cropping text with Ken Burns).

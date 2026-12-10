# Lessons from recording (read before starting)

Each item cost real time once. Grouped by where it bites.

## Capture

- **Pagers hang a pty.** `run.sh` runs commands in a pseudo-terminal (for colours), so `git
  show/diff/log` opens `less` and waits forever. Always `git --no-pager …` (or `GIT_PAGER=cat`).
  Same for `psql` (`-P pager=off`), `systemctl`, `journalctl`.
- **Terminal control junk** (`ESC[?2027$p`, `ESC[6n`, `^@`) from interactive CLIs (trino, docker)
  is stripped by `term_shot.py`; if a new kind shows up in a shot, extend its `NON_SGR` regex.
- **Docker compose `up` output** is redraw noise; capture `docker compose ps -a --format 'table …'`
  instead, with only the columns worth reading.
- **Colours unreadable on dark**: ANSI blue (tree, ls) — the renderer uses the dracula scheme.
- **Wide output**: let `term_shot.py` auto-fit (DejaVu 22 px → Ubuntu Mono ≥ 20 px). Never shrink
  below 20 px; if it still wraps, choose a narrower real command (e.g. `jq` to select fields,
  `column -t`) rather than faking the layout.
- **JSON output** is unreadable in one line: pipe through `jq .` (and show that in the prompt).
- **Pkill patterns can match your own shell** (`pkill -f less` killed the running command).
- **Don't paste secrets into shots**: one-time sign-in codes, tokens, passwords. Redact in your
  own logs too; a config shot should show the *name* of the password variable.

## Web UIs

- **Persistent profile** keeps a console login across steps (`web_shot.py`), but UIs that store
  pane/toggle state in localStorage (Dagster) then flip state on every visit — use a fresh
  context per shot for those (`extras/dagster_run_shots.py`).
- **Filter boxes with autocomplete** mangle typed text; use URL query parameters when the UI has
  them (Dagster `?logs=step:<key>`).
- **First-run dialogs** ("join the community") appear in fresh contexts: click Skip if present.
- **Placeholders use Unicode** (`Filter…` with an ellipsis): select inputs by
  `input[placeholder^="Filter"]`, not by exact text.
- **Narrow layouts** (content column ~900 px) look tiny at 1920x1080: `--zoom 1.7` at capture
  time. For a shot that must stay from an earlier point in the story, crop 960x540 of the
  original and scale 2x with ffmpeg (lanczos), keep the original, and note it.
- **"Launch from the UI"**: click the real button with Playwright, then find the run id via the
  app's API. Reload the code location/app after regenerating code the UI loaded at startup.
- **Opening a browser on the user's desktop**: commands like `console open` call `xdg-open`;
  prefer a `--no-browser` flag and use the printed URL in Playwright.

## Systems under demo

- **Schedulers pre-empt your step**: an hourly job that runs `sync` before the recorded `sync`
  leaves nothing to show. Pause schedules while recording change steps; resume at the end; log it.
- **Shared state**: check docker volumes, databases and object stores before `down -v`; back up.
- **Memory**: a Trino/Polaris/Dagster stack wants ~6 GB free; browsers eat it — ask the user to
  close apps rather than swapping.
- **Derived state goes stale**: anything compiled/indexed from the project (a knowledge ledger,
  docs index, dbt manifest) must be rebuilt after changes, or checks report stale results. Show
  the stale failure if it happened — it is honest and instructive — then rebuild and re-run.
- **Product bugs found while recording are the most valuable output.** Stop, report with
  evidence, let the user choose; after a fix, re-take forward from the affected step.

## Narration and audio

- **Voices differ in speed**: Piper `en_US-ryan-high` speaks ~195 wpm, so 160 words ≈ 49 s.
  Size text by measured duration, not word count.
- **Imprecise numbers creep in** when paraphrasing ("fifty thousand rows"): use the exact figure
  or none.
- **Re-read after every edit for grammar** — TTS reads mistakes aloud ("every row … keep their").
- **Reusing narration across a re-take** is fine only if every claim still matches the new
  output; diff the facts (counts, ids, pass/fail) before reusing.

## Video

- **Ken Burns on text**: zoom ≤ 4%, pan only between the left edge and the centre — terminal
  text starts at the left margin, and a 6% full-width pan cut the first characters off.
- **Titles**: drawtext with its own `box=1` so the box fits any title length; show ~4 s.
- **Timing**: segment = 0.6 s + narration + 0.9 s; shots split evenly with 0.6 s crossfades, so
  the audio stays in sync without per-shot timing work.
- **Subtitles** are read, not heard: reverse TTS spellings, ≤ 2 lines of ~46 chars, timed by
  character share within the narration.
- A 14-minute, 15-step video renders in ~6 min with 3 parallel segment jobs on 12 cores.

# Test report — narrated-demo-video → EKOS Witness

Run by Claude Code following `TESTPLAN.md`, started 2026-12-10 16:52 CET.


> **Note (2026-12-10):** this report is the run of `TESTPLAN.md` against the project's previous name,
> `narrated-demo-video` (CLI `vac`, `$VAC_HOME`, `/opt/vac`, image `narrated-demo-video`), at its commit `ce3c2c1`.
> The project was then renamed to EKOS Witness and given the evidence manifest (`evidence.py`, `provenance.py`,
> `witness evidence|pack`). The fixes below were carried over to this repository as:
>
> | here | was | fix |
> |---|---|---|
> | `b4a1da4` | `bbf3ea2` | Dockerfile: `libatomic1` |
> | `a60cf0c` | `31e45fa` | setup.sh: DejaVu check vs `grep -q` + pipefail |
> | `54b1bc6` | `f32aa87` + `ce3c2c1` | Dockerfile: chmod in the setup layer (image size), `mkdir -p hf cache` for `WITH_ANIM=0` |
> | `d83e300` | `2ca4c9f` | Dockerfile: kit readable for non-root runs |
> | `ff41c26` | `0167d8f` | `witness new` / `anim init`: dangling `tools` link |
>
> Not yet re-run under the new name: the full plan (the evidence features are new and untested by this report).
> README open issues R1/R2 (install line) are fixed in `eb31f72`; machine details, local paths and private demo names are redacted.

## Summary

| Phase | Result | Time | Notes |
|---|---|---|---|
| 0 prepare | PASS | <1 min | own git repo created (`4f93eca initial import`) |
| 1 static checks | PASS | ~1 min | shellcheck not installed (skipped) |
| 2 host install | PASS (after fix) | 159 s | needed `espeak-ng` CLI (user installed); DejaVu check bug fixed `31e45fa`; 162 wpm |
| 3 hello-cli e2e | PASS | 38 s record + 16 s build | streams/durations exact; Whisper WER 1.5 %; fade ends ~13 % above black (minor) |
| 4 animated cut | PASS | 48 s timing, 24 s render | 0 issues, counter 5,050, label only with `BRAND=ekos`, offline fonts byte-identical |
| 5 regression (EKOS) | PASS | 168–257 s per build | 3 demos: durations/chapters/srt identical, SSIM 1.000; anim scene SSIM ≥ 0.997; EKOS phonemes OK |
| 6 Docker | PASS (after 5 fixes) | build 860 s → 297 s | offline + non-root OK, = host build, WER 1.5 %; images 10.5 → 5.88 GB (anim), 5.8 → 3.48 GB (no anim) |
| 7 clean-machine README | **FAIL as written** / PASS with 2 additions | 89 s / 314 s | README needs `libatomic1` and `setup.sh --with-deps` |
| 8 as a Claude skill | PASS | 125 s | followed SKILL.md, honesty rules kept; narration shorter than the 50–70 s target, logged |

**Verdict: ready to publish on GitHub after the README is corrected for R1/R2 below** (two lines). Everything else
works end to end with the real voice, real Whisper and real Docker, and reproduces the original EKOS videos exactly.

## Environment

- OS: an Ubuntu 22.04-based desktop Linux, x86_64
- Python 3.10.12; ffmpeg 4.4.2-0ubuntu0.22.04.1; Docker 29.1.3
- CPU only (12 threads, 62 GiB RAM); no GPU used
- Pre-existing: `tesseract`, `piper`, `whisper` on PATH; `espeak-ng` **CLI missing** (only `libespeak-ng1` + data installed); no `$VAC_HOME` yet.

## Phase 0 — prepare: PASS
- `chmod +x` on all scripts; `git init` + `initial import` commit (`4f93eca`). Note: the folder sits inside the
  a parent git repository; the new repo is nested (parent sees it as an untracked folder, as before).

## Phase 1 — static checks: PASS
- `bash -n`: 7/7 OK (setup.sh, doctor.sh, bin/vac, scripts/run.sh, scripts/narrate.sh, anim/timing/run.sh, examples/hello-cli/record.sh).
- Python parse (`ast.parse`): 12/12 OK.
- shellcheck: not installed — skipped.
- Product/path grep (`ekos|/mnt/|/home/` in scripts bin setup.sh doctor.sh Dockerfile SKILL.md): only
  `scripts/anim/lib/icons.js:34: I.ekos = I.mascot` (allowed back-compat line).
- `brand.py`: default → 1 layer, 24 spoken pairs, 7 pronunciations, 2 aliases, mascot label "".
  `BRAND=ekos` → 2 layers, 51/11/8, mascot label "EKOS". `BRAND=nonexistent` → exit 1,
  `BRAND=nonexistent: no folder …/brands/nonexistent` (clear).
- `readable("the U U I D and the I D, S Q L via sequel lite")` → `the UUID and the ID, SQL via SQLite` ✔
- `$DEMO/brand` override: `DEMO=/tmp/vac-test/b` shows `"step_label": "PART {n}"` ✔

## Phase 2 — host install: PASS (after fix `31e45fa`, and the user installing `espeak-ng`)
- First attempt: `setup.sh` exited at once — `espeak-ng` CLI missing (user ran `sudo apt install espeak-ng`), then
  "missing system tools: fonts-dejavu-core" although DejaVu is installed → pipefail/SIGPIPE bug, fixed in `31e45fa`.
- `./setup.sh --anim --offline-fonts`: **159 s**, exit 0. Sizes: `venv` 186 MB, `venv-kokoro` 1.3 GB, `venv-anim` 2.0 GB.
  CPU torch wheels from download.pytorch.org worked on Python 3.10; Kokoro installed fine.
  Playwright prints "BEWARE: your OS is not officially supported" (an Ubuntu derivative) and uses its ubuntu22.04 build: works.
- `doctor.sh`: all ✓ (required, voice, animation incl. "scene fonts local"); `ready`.
- `doctor.sh --voice`: `kokoro:am_michael`, 32 words, 11.8 s → **162 wpm** (short sample; real narrations below: 145–169 wpm,
  slightly above the 140–155 the plan expected).
- `config.env` written (VAC_HOME, VAC_PY, KOKORO_PYTHON, QWEN_TTS_PYTHON, WHISPER). `scripts/anim/lib/fonts.css` now holds
  six local `@font-face` rules (`fonts/nunito-{600..900}.woff2`, `fonts/jetbrains-mono-{500,700}.woff2`).
- Note: `--offline-fonts` rewrites the **tracked** file `scripts/anim/lib/fonts.css`, so the checkout is dirty after
  setup (`git status`: `M scripts/anim/lib/fonts.css`) and a later `git pull` can conflict. See open issues.

## Phase 3 — hello-cli end to end with the real voice: PASS
- `record.sh /tmp/vac-test/hello`: **38 s**; 3 steps, narrations 15.3 / 22.5 / 14.4 s (169 / 155 / 167 wpm).
- Review page (Chromium screenshot `/tmp/vac-test/hello-review.png`): 3 steps, 3 shots, 3 `<audio>` players with the
  three `narration.wav`; narration text matches the shots (1,197,714; 5050).
- `vac build --name hello-cli`: 16 s; `--burn-subs`: 18 s (note: `--burn-subs` appends `-burned` to `--name` itself).
- ffprobe: h264 1920×1080 30/1 · aac 48000 Hz 2 ch · mov_text subtitle ✔ (burned version: h264 + aac, no subtitle track ✔).
- Segments = 0.6 + narration + 0.9 **exactly** (16.800, 23.975, 15.875); final 56.672 s vs sum 56.650 s (+0.022) ✔.
- Frames looked at (`/tmp/vac-test/hello/video/frames/`): title card at 3 s ✔; 19.3 s (2.5 s into step 01) STEP 01 strip +
  title ✔; 22.6 s strip gone ✔; burned 25 s two-line subtitle on a box ✔; last frame fading (see note).
- Fade-out: luma of the last 0.43 s falls 33.2 → 18.2 (black = 16 in limited range), i.e. the last frame keeps ~13 % of
  the picture's brightness; visibly very dark but not fully black. Minor; listed under open issues.
- **Whisper hearing check** (`base.en` on the final MP4): **WER 1.5 %** (134 reference words, 2 edits: "Nis follow" →
  "Nisfollow"). Heard as "1,197,714" and "5,050" ✔.

## Phase 4 — animated cut: PASS
- `vac anim init` → kit in `$DEMO/anim`; `vac anim timing` (real Whisper, CPU, 3 steps): **48 s**.
- `vac anim check 02-sum`: `0 issue(s)`, no "cues not matched" line (render.py prints it for any estimated / NOT FOUND cue).
- Stills 2, 8, 15, 20 s (`/tmp/vac-test/hello/anim/stills/grid.png`): at 8 s the counter reads **5,050**, sticker "the real
  output" beside `5050`; at 15 s the mascot appears **without a label** (default brand). 20 s is past the 15.9 s step and
  repeats the last state. `BRAND=ekos` still at 15 s: mascot labelled **EKOS** ✔.
- Offline: still at 8 s re-rendered inside `unshare -rn` (curl: "Could not resolve host") is **byte-identical** to the online
  still (SSIM 1.000000); fonts.css has no network URL → scenes render in Nunito offline ✔.
- `vac anim render 02-sum`: 477 frames in 24 s; `vac anim build --name hello-animated`: 14 s.
  Duration **56.672 s = stills version** ✔; h264 1920×1080 + aac + mov_text. Frame at 48.8 s shows counter + sticker in the final MP4.

## Phase 5 — regression against the original skill (EKOS demos): PASS

Demos copied with `rsync -a --exclude video --exclude anim/clips --exclude archive-take*` to `/tmp/vac-test/reg-<name>/`,
`tools` re-linked to this repo's `scripts/`, then `BRAND=ekos DEMO=… bin/vac build --name reg`. Compared with
`regcmp.py` (ffprobe durations of the final MP4 and of every `video/segments/*.mp4`, chapter m:ss from cumulative
segment durations as in `references/publishing.md`, `.srt` word stream via difflib, SSIM via `ffmpeg -lavfi ssim` at
3 s, 25 %, 50 %, 75 %, end − 3 s). Originals untouched.

| Demo (original) | Build time | Total orig / new | Max segment Δ | Chapters | SRT text | SSIM (5 frames) |
|---|---|---|---|---|---|---|
| demo A, *Ask your data* (source of `examples/ekos-ask-your-data`; 11 steps) | 168 s | 619.338 / 619.338 s | 0.000 s | 11/11 identical | 1843 words, identical; cue splits differ (178 vs 181 cues) | 1.000000 ×5 |
| demo B (16 steps) | 257 s | 824.092 / 824.092 s | 0.000 s | 16/16 identical | 206 cues, identical | 1.000000 ×5 |
| demo C (12 steps) | 206 s | 687.158 / 687.158 s | 0.000 s | 12/12 identical | 174 cues, identical (1717 words) | 1.000000 ×5 |

- The MP4s are not byte-identical (`cmp` differs at byte 35, container metadata), so they were really re-encoded; the
  side-by-side frames (`/tmp/vac-test/reg-frames/*-pair.png`) were looked at: same picture, step strip, text.
- demo A's cue-split difference: the original was built on 9 Nov with an older `make_video.py`, which wrapped cues
  differently; the 1 Dec demo B matches cue for cue. No spoken pair was lost (word streams identical).
- **Animated scene**: in the demo A copy, `vac anim init` (repo kit over the old one), `BRAND=ekos vac anim check
  06-guardrail-delete 11-recap` → 0 issues each; `vac anim render 11-recap`: 1812 frames in 96 s, 60.400 s = original clip.
  SSIM vs the original clip at 5/20/45/56 s: 0.9975, 0.9972, 0.9989, 0.9986 (antialiasing); side-by-side at 45 s looked at —
  same card, text, EKOS-labelled mascot (the old `I.ekos()` call still works).
- **Pronunciations**: `kokoro_tts.py --show "EKOS"` → `ˌikˌAˌOˈɛs` (spelled out) by default, `ˈikOs` with `BRAND=ekos` ✔.
- **Re-synthesis**: demo A turned out to be voiced with **Piper ryan-high** (its RUNLOG), so Kokoro gives a different
  length (57.6 → 71.7 s) — not a regression, but a reminder that a demo must keep its voice (SKILL.md says so).
  Demo C was voiced with `kokoro:am_michael`: re-synthesizing `12-recap` with `BRAND=ekos` gives
  **53.775 s = original 53.775 s** (WAV bytes differ slightly, neural TTS); Whisper hears "ECOS" (= /ˈikOs/), WER 3.8 %.
  Original WAVs were put back in the copies afterwards.

## Phase 6 — Docker: PASS (after fixes `bbf3ea2`, `f32aa87`, `2ca4c9f`, `0167d8f`)
1. Build: first attempt failed after 79 s (`libatomic.so.1`, fixed `bbf3ea2`). Then `docker build -t narrated-demo-video .`
   **860 s, 10.5 GB**; `WITH_ANIM=0` **423 s, 5.8 GB**. `docker history`: the warm-up layer was **5.07 GB** for 452 MB of
   weights (`/opt/vac/hf` 313 MB + `cache` 139 MB) because its `chmod -R a+rX /opt/vac` copied the whole tree into the layer.
   Fixed `f32aa87` → image **5.88 GB**, warm-up layer 488 MB, rebuild 294 s. That fix broke `WITH_ANIM=0` (`chmod:
   cannot access '/opt/vac/cache'`, only Whisper creates it) — caught by the final rebuild, fixed `ce3c2c1`.
   **Final images (HEAD `ce3c2c1`): `latest` (anim) 5.88 GB, 297 s; `noanim` 3.48 GB, 179 s** (cached apt layer).
   Both: `doctor` → `ready` as `-u 1000` with `--network none`; full offline non-root narrate → review → build gives
   the same narration lengths (15.300 / 22.475 / 14.375 s) and a 56.7 s MP4; `anim init` on a host-made folder → rc 0.
2. `docker run --rm narrated-demo-video doctor` → all ✓ except optional piper; `ready`.
3. Non-root offline flow on `/tmp/vac-test/hello-docker` (copy without `video/`, `anim/` and every `narration.wav`):
   - First attempt as `-u 1000:1000`: `bash: /usr/local/bin/vac: Permission denied`. `COPY` keeps the build context's
     modes, and this working copy was 0700/0600 (git itself records 755/644, so a fresh clone would not hit it). Fixed
     `2ca4c9f` (chmod `/opt/narrated-demo-video` in the setup layer).
   - `--network none -e HOME=/tmp -u 1000:1000`: `narrate` ×3 **41 s** (15.300 / 22.475 / 14.375 s — identical to the host
     to the millisecond), `review`, `build` **16 s** → 56.672 s (host 56.672 s, Δ 0.000) ✔; h264 1920×1080 30 fps, aac
     48 kHz, mov_text ✔; `.srt` identical to the host's ✔; files owned by 1000:1000 ✔; Whisper **WER 1.5 %** ✔.
4. Web shot: `python3 -m http.server 8765` on the host, `docker run --network host … web-shot
   http://localhost:8765/review.html steps/01-table/web.png` → 3 s, PNG 1920×1080 of the review page (looked at),
   owned by 1000; `.browser-profile` created in the demo ✔.
5. Animated cut in the container (offline, non-root): `anim init` printed `ln: failed to create symbolic link
   '/demo/tools': File exists` and exited non-zero — the host-made `tools` link dangles inside the container and
   `[ -e ]` is false for it. Fixed `0167d8f` (also in `vac new`), verified by mounting the patched `bin/vac`.
   `anim timing` 36 s, `anim check 02-sum` 0 issues, `anim render` 477 frames in 25 s, `anim build` → 56.672 s;
   frame at 48.8 s vs the host's: SSIM 0.998 ✔.
6. `tools` link: `vac new /work/nd` in the container makes `tools -> /opt/narrated-demo-video/scripts` (dangles on the
   host). Host `vac run / term-shot / narrate / review / build` on that folder all worked (4.0 s video) → **the scripts
   do not depend on the link** ✔.

## Phase 7 — clean-machine README test: FAIL as written (details below)
Fresh `ubuntu:24.04`, repo = `git clone` of this repo (normal modes, no `config.env`), copied in; a normal user `dev`
with sudo (as on a desktop). Script `/tmp/vac-test/clean-run.sh`, log `/tmp/vac-test/logs/clean-machine.log`.

**7a — README "As scripts", literally** (after `apt-get update`, which any fresh container needs):
1. `sudo apt install ffmpeg espeak-ng fonts-dejavu-core fonts-ubuntu python3-venv tesseract-ocr` → OK.
2. `./setup.sh` → **exit 127** after 10 s: `playwright/driver/node: error while loading shared libraries: libatomic.so.1`.
3. `./doctor.sh` → `✗ chromium does not launch (setup.sh --with-deps)`.
4. `record.sh /tmp/hello` → fails (same libatomic error); `vac build` → `FileNotFoundError: /tmp/hello/review.html`.

README gaps found:
- **R1** the apt line lacks `libatomic1` (needed by Playwright's node driver on minimal Ubuntu 24.04; same root cause as
  the Docker fix `bbf3ea2`).
- **R2** the quick start runs `./setup.sh` without `--with-deps`; on a machine without a desktop browser stack Chromium's
  system libraries are missing. doctor.sh does say what to do, the README doesn't.
- **R3** (minor) the apt line needs a prior `sudo apt update` on a fresh system; also `curl` is only needed for
  `--offline-fonts` (not in the list, present on most desktops).
- (Not a README fix I made: documentation changes are left to the author.)

**7b — README + R1 + R2** (`/tmp/vac-test/clean-run2.sh`, log `clean-machine2.log`): apt line 67 s ✔ → `apt install
libatomic1` ✔ → `./setup.sh --with-deps` 140 s ✔ → `./doctor.sh` exit 0 (only optional "–": piper, whisper, Google
fonts) → `record.sh /tmp/hello` 70 s ✔ → `vac build` 15 s ✔ → `hello-cli.mp4` 56.671 s (host: 56.672 s). Total 314 s.

## Phase 8 — as a Claude skill: PASS
- Repo cloned to `/tmp/vac-test/skills/narrated-demo-video`; to avoid clashing with the original user skill of the same
  name (not touched), a copy was put in a throwaway project `/tmp/vac-test/p8/.claude/skills/` with frontmatter
  `name: narrated-demo-video-oss`. Headless session: `claude -p "record a narrated 2-step demo of git --version and
  git log --oneline -3 in /tmp/vac-test/gitdemo …"` (non-interactive, acceptEdits; Bash/Read/Write/Edit/Skill allowed).
- Result: **success in 125 s, 17 turns**; `video/git-demo.mp4` 75.6 s + `.srt` + `review.html` + `RUNLOG.md`.
- What it did: loaded the skill (SKILL.md), read `references/lessons.md`, ran `doctor.sh`, `vac new`, captured with
  `vac run` (true `cmd.sh` per step), `vac term-shot`, **Read both shots**, wrote narration, `vac narrate`, `vac review`,
  `vac build`, then extracted and looked at frames (title, crossfade, end of pan).
- Honesty: every spoken value is on screen (`git version 2.34.1`, hashes 2ca4c9f/f32aa87/31e45fa, branch names);
  hashes spoken letter by letter and mapped back through `$DEMO/brand/spoken.tsv` — the `.srt` shows `2ca4c9f`,
  `git --version`, `2.34.1`, no spoken spellings left. It used `git --no-pager` (the pager trap from lessons.md) and
  showed the full command as typed. RUNLOG.md records pre-flight, every choice and the run.
- What misled or was ignored: narrations are 26.5 s / 46.1 s, below SKILL.md's 50–70 s target — the agent judged the
  target too long for a 2-command demo and logged why (reasonable; SKILL.md could say the target scales with content).
  Nothing else was misread.

## Fixes

| Commit | Fix |
|---|---|
| `bbf3ea2` | Dockerfile: add `libatomic1` — Playwright's bundled node driver failed with `libatomic.so.1: cannot open shared object file` on `ubuntu:24.04`, so `docker build` stopped at `setup.sh` (exit 127). |
| `31e45fa` | setup.sh: the DejaVu check `fc-list | grep -qi "DejaVu Sans"` under `set -o pipefail` failed whenever `fc-list` got SIGPIPE (many fonts installed) → "missing system tools: fonts-dejavu-core" although the font is installed. Now `grep -i … >/dev/null`. |

| `f32aa87` | Dockerfile: recursive `chmod` moved from the warm-up layer into the setup layer (warm-up chmods only `hf`/`cache`): image 10.5 → 5.88 GB, nothing else changes. |
| `2ca4c9f` | Dockerfile: `chmod -R a+rX /opt/narrated-demo-video` so `docker run -u $(id -u)` can run `vac` whatever the build context's umask. |
| `ce3c2c1` | Dockerfile: `mkdir -p /opt/vac/hf /opt/vac/cache` before the warm-up chmod — `f32aa87` had broken `--build-arg WITH_ANIM=0`. |
| `0167d8f` | bin/vac: `vac new` / `vac anim init` treat an existing (dangling) `tools` symlink as present instead of failing under `set -e`. |

## Open issues (not fixed: documentation or behaviour — the author's call)

1. **README install (R1, R2 — blocks "works from the README")**: add `libatomic1` to the apt line and say
   `./setup.sh --with-deps` (or "run it if doctor says Chromium won't launch") in the quick start; also mention
   `sudo apt update` first (R3, minor). Evidence: `/tmp/vac-test/logs/clean-machine.log`.
2. **`setup.sh --offline-fonts` rewrites the tracked `scripts/anim/lib/fonts.css`** → dirty checkout after setup, conflicts
   on `git pull`, and a careless commit would publish the local variant. Option: generate `fonts-local.css` (gitignored)
   and have `style.css` prefer it, or keep `fonts.css` untracked with a template.
3. **Fade-out ends ~13 % above black** (last frame luma 18.2 vs 16; picture 33.2). Visible only on a frame grab; the
   `fade=out` likely ends one or two frames after the last frame. Cosmetic.
4. **Docker image size** 5.88 GB (anim) is mostly two CPU-torch venvs (Kokoro 1.5 GB, Whisper 2.2 GB) and Chromium
   (700 MB). A shared venv for Kokoro + Whisper would save ~1 GB; README's "~+1 GB" for animation is about right.
5. **SKILL.md narration target 50–70 s** is stated without "for content-rich steps"; the phase-8 agent rightly went
   shorter and logged why. Could say the target scales with what is on screen.
6. Demo A's original `.srt` (built 9 Nov) has different cue splits from today's `make_video.py` (same words). Expected
   drift; only matters if someone diffs old subtitles.
7. Playwright warns "your OS is not officially supported" on an Ubuntu derivative and uses its ubuntu22.04 build; works.
8. `shellcheck` was not available; style not checked.


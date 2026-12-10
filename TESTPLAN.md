# Verification test plan — EKOS Witness (ekos-witness)

For Claude Code, run on the developer's machine from the repo root
(this repository's root).
Goal: prove that the open repo works end to end with a **real voice, real Whisper and real Docker**,
and that it still produces the same EKOS videos as the original skill. Write results to
`TEST-REPORT.md` as you go (one section per phase: commands, timings, PASS/FAIL, evidence).

## Ground rules
- **Do not touch** the original skill (if installed) or any existing demo folder. Copy a demo to `/tmp` before rebuilding it.
- All test output goes under `/tmp/witness-test/`.
- Small, obvious bugs in the repo (a typo, a wrong path, a missing `chmod`): fix, commit separately, list each in the
  report under "Fixes". Anything that changes behaviour or design: **stop and ask**.
- Look at every frame you extract (Read the PNG). "The command exited 0" is not a pass for video output.
- Record wall-clock time for each phase (installs, renders, docker build).

## Phase 0 — prepare
1. `chmod +x setup.sh doctor.sh bin/witness scripts/*.sh scripts/anim/timing/run.sh examples/hello-cli/record.sh`
2. `git init && git add -A && git commit -m "initial import"` (if not a repo yet), so every fix is a visible diff.
3. Record in the report: OS, `python3 -V`, `ffmpeg -version | head -1`, free RAM/disk, CPU count, GPU (if any).

## Phase 1 — static checks (≈1 min)
- `bash -n` on every `*.sh` and `bin/witness`; `python3 -m py_compile` on every `*.py`; `shellcheck` if installed (report, don't fix style).
- `grep -rniE "ekos|/mnt/|/home/" scripts bin setup.sh doctor.sh Dockerfile` → only the product name
  ("EKOS Witness", `ekos-witness`) and the `I.ekos = I.mascot` back-compat line are allowed (no EKOS-the-product words, no local paths).
- `python3 scripts/brand.py`, `BRAND=ekos python3 scripts/brand.py`, `BRAND=nonexistent python3 scripts/brand.py` (must fail with a clear message).
- Spoken-pair order: in Python, `import make_video as mv; mv.readable("the U U I D and the I D, S Q L via sequel lite")`
  must give `the UUID and the ID, SQL via SQLite`.
- `$DEMO/brand` override: make `/tmp/witness-test/b/brand/brand.json` with `{"step_label": "PART {n}"}` and check
  `DEMO=/tmp/witness-test/b python3 scripts/brand.py` shows it.

## Phase 2 — host install (≈10–20 min, mostly downloads)
1. `./setup.sh --anim --offline-fonts` (use `--with-deps` only if `doctor.sh` says Chromium won't launch; it needs sudo).
2. `./doctor.sh --voice` → no ✗; note the words per minute (expect ≈140–155 for `kokoro:am_michael`) and listen-proxy below.
3. Check `config.env` was written and `scripts/anim/lib/fonts.css` now points at local `fonts/*.woff2`.
4. Watch for: Kokoro on your Python version, torch CPU wheels from `download.pytorch.org`, espeak-ng present.

## Phase 3 — hello-cli end to end with the real voice (≈3 min)
1. `./examples/hello-cli/record.sh /tmp/witness-test/hello`
2. Open `/tmp/witness-test/hello/review.html` in a browser; screenshot it; check 3 steps, shots, audio players.
3. `DEMO=/tmp/witness-test/hello bin/witness build --name hello-cli` and `… build --name hello-cli --burn-subs`.
4. Checks:
   - `ffprobe` streams: h264 1920x1080 30 fps, aac 48 kHz stereo, mov_text subtitle (soft version).
   - Final duration = sum of segment durations (±0.1 s); each segment = 0.6 + narration + 0.9 s.
   - Frames (`ffmpeg -ss T -i … -frames:v 1`): title card at 3 s; step 01 at 2.5 s into its segment (STEP 01 strip visible);
     a frame 1 s after the strip is gone; last frame fades to black; burned-subs version shows a 2-line subtitle.
   - **Hearing check without ears:** transcribe the final MP4 with Whisper (`base.en`) and compare with the three
     `narration.txt` files (word error rate; report it; > 10 % is a FAIL — likely a pronunciation or cut-off problem).
     Confirm "one million, one hundred and ninety seven thousand…" and "five thousand and fifty" are heard.

## Phase 3b — evidence manifest (≈5 min)
On a copy (`cp -r /tmp/witness-test/hello /tmp/witness-test/ev`), with `DEMO=/tmp/witness-test/ev`:
1. `bin/witness review` → `evidence.json`, `evidence.md`; 0 warnings; every shot has a `*.evidence.json` sidecar.
2. `ffprobe -show_entries format_tags=comment` on the built MP4 shows the same evidence id as `evidence.json`.
3. `bin/witness evidence --verify` → exit 0.
4. Tamper tests, one at a time, restoring after each (keep the outputs in the report):
   - append a line to `steps/01-table/output.txt` → `--verify` exits 1 naming that file; `witness evidence` warns
     "source … changed after the shot"; `witness build` prints the evidence warning.
   - add "5051" to `steps/02-sum/narration.txt` → warning "narration says 5051 — not found".
   - replace a shot with a copy made by plain Playwright/ffmpeg (no sidecar) → "no provenance".
   - point a step-02 shot's sidecar at step 01's output (copy sidecar + shot) → "made from another step's output".
5. `bin/witness pack /tmp/witness-test/ev.tar.gz` → list its contents; it must contain every file in `evidence.json`.
6. Open `review.html`: header shows the evidence id; each step's Evidence block lists commands, sources, hashes.

## Phase 4 — animated cut (≈5–10 min)
1. `DEMO=/tmp/witness-test/hello bin/witness anim init`; copy `examples/hello-cli/anim-scenes/02-sum.html` to `…/anim/scenes/`.
2. `bin/witness anim timing` (real Whisper), then `bin/witness anim check 02-sum` → **0 issues and no "estimated"/"NOT FOUND" cues**.
3. `bin/witness anim still 02-sum --frames-at 2,8,15,20` and look at each: counter reaches 5,050, sticker beside "5050", mascot with
   **no label** (default brand). Repeat one still with `BRAND=ekos` → mascot labelled EKOS.
4. `bin/witness anim render 02-sum && bin/witness anim build --name hello-animated`; duration equals the stills version (±0.1 s).
5. Confirm fonts are Nunito (not a fallback) in a still — scenes must render with the network off:
   rerun one still with networking disabled (e.g. `unshare -rn` or Wi-Fi off) and compare.

## Phase 5 — regression against the original skill (EKOS demos)
For each existing demo you can find (your own demo folders made with the original skill; ask if unsure where they are):
1. `rsync -a --exclude video --exclude anim/clips <demo>/ /tmp/witness-test/reg-<name>/`, replace its `tools` link with this repo's `scripts/`.
2. `BRAND=ekos DEMO=… bin/witness build --name reg` → compare with the original MP4: total duration, per-segment durations,
   chapter times (publishing.md script), `.srt` diff (expect identical text; differences = a spoken pair lost in the split),
   and SSIM of 5 matching frames (`ffmpeg -lavfi ssim`); SSIM ≥ 0.98 expected.
3. If the demo has an animated cut: re-render one scene with `BRAND=ekos` and compare a still with the original clip frame.
4. Re-synthesize one step's narration with `BRAND=ekos` and check `kokoro_tts.py --show "EKOS"` gives `ˈikOs`
   (and without BRAND it does not) — the pronunciations moved to `brands/ekos/`.

## Phase 6 — Docker (≈15–30 min build)
1. `docker build -t ekos-witness .` (time it; record image size); also `--build-arg WITH_ANIM=0` (size).
2. `docker run --rm ekos-witness doctor` → no ✗.
3. Copy `/tmp/witness-test/hello` to `/tmp/witness-test/hello-docker`, delete `video/` and all `narration.wav`, then as non-root and offline:
   `docker run --rm --network none -e HOME=/tmp -u $(id -u):$(id -g) -v /tmp/witness-test/hello-docker:/demo ekos-witness narrate steps/01-table`
   (all three steps), then `review`, then `build --name hello-cli`.
   - Must work with `--network none` (weights baked in, `HF_HUB_OFFLINE=1`).
   - Output files owned by your user; duration within ±0.3 s of the host build; Whisper WER check as in phase 3.
4. Web shot from the container: start `python3 -m http.server 8765` on the host in some folder and run
   `docker run --rm --network host … web-shot http://localhost:8765 steps/01-table/web.png`; look at the PNG.
5. Animated cut inside the container (`anim timing/check/render/build`) on the same folder.
6. `tools` symlink: `witness new` inside the container creates a link to `/opt/...` — check that host-side `witness` still works on
   that folder (scripts must not depend on the link; report if they do).

## Phase 7 — clean-machine README test
In a fresh `ubuntu:24.04` container (repo mounted read-only, copied inside), follow README "As scripts" **literally**:
apt line from README → `./setup.sh` → `./doctor.sh` → hello-cli record + build. Every place where the README is wrong,
incomplete or needs a step it doesn't mention is a FAIL — list them.

## Phase 8 — as a Claude skill
1. Copy the repo to `/tmp/witness-test/skills/ekos-witness` (not into `~/.claude/skills`, the original lives there).
2. In a new Claude Code session with that folder added as a skill, ask: "record a narrated 2-step demo of `git --version`
   and `git log --oneline -3` in /tmp/witness-test/gitdemo". Check that it reads SKILL.md, uses `witness`, writes RUNLOG.md,
   says only on-screen numbers, and produces an MP4. Note anything in SKILL.md that misled it.

## Phase 9 — rename leftovers
`grep -rnE "\\bvac\\b|VAC_|narrated-demo-video" --exclude=TESTPLAN.md .` → nothing. The CLI is `witness`, env vars are `WITNESS_*`,
the install home is `~/.local/share/ekos-witness`, the image is `ekos-witness`.

## Report format (`TEST-REPORT.md`)
- Summary table: phase · PASS/FAIL · time · notes.
- Environment, install times, image sizes, voice wpm, Whisper WER per video, SSIM values.
- Fixes made (commit hash + one line each). Open issues (with evidence: command, output, frame).
- A clear verdict: ready to publish on GitHub / blocked by …

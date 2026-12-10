# EKOS Witness

**Demo videos you can audit.** Witness records software actually running — the real commands, their real output, real screenshots — narrates it with a local voice, and builds a 1080p MP4 with step titles, crossfades, gentle motion and subtitles (and, if you want, an animated explainer cut). Every shot carries an **evidence record**: what it was made from, with SHA-256 hashes, collected into one manifest whose id is stamped into the video.

It follows the idea behind [EKOS](https://github.com/alexeyban/EKOS): nothing is asserted without evidence. EKOS does it for enterprise facts; Witness does it for demo videos.

It works as a **Claude skill** (Claude records the demo step by step, writes narration only from what was captured, and stops to ask when the product itself breaks) and as **plain scripts** — the `witness` CLI or a Docker image.

```
steps/01-install/   cmd.sh  output.txt  shot-1.png  shot-1.png.evidence.json  narration.txt  narration.wav
steps/02-first-run/ …
evidence.json   ← every file of every step with SHA-256, shot provenance, warnings, the evidence id
review.html     ← every step: shots, narration, audio, evidence; the video's source of truth
video/demo.mp4  (metadata: evidence sha256:…)   video/demo.srt
```

## Evidence, not claims

- **Every shot has provenance.** `witness term-shot` records the output file it rendered (and its hash), the command as typed and the lines shown; `witness web-shot` the URL asked for and the URL the browser ended on.
- **Checks before you publish.** `witness review` warns about a shot without provenance, a shot or output edited after the shot was taken, a shot made from another step's run, and a number in the narration that none of the step's outputs contains.
- **One id per video.** The evidence id (SHA-256 over every file's hash) goes into the MP4's metadata. `witness evidence --verify` recomputes it; `witness pack` bundles commands, outputs, shots and hashes so viewers can check them.
- **The rules** (every shot from a run, every narrated number on screen, failures logged, one step = one run) are in [SKILL.md](SKILL.md#the-honesty-rules-in-one-place).

## Quick start

### As a Claude skill

```bash
git clone https://github.com/alexeyban/ekos-witness ~/.claude/skills/ekos-witness
~/.claude/skills/ekos-witness/setup.sh          # add --anim for the animated cut
```
Then ask Claude something like "record a narrated demo of `mytool init` → `mytool sync`, about 5 minutes".

### As scripts

```bash
./setup.sh && ./doctor.sh                               # minimal system / server: ./setup.sh --with-deps
./examples/hello-cli/record.sh /tmp/hello               # title card, two real commands, narration
DEMO=/tmp/hello bin/witness build --name hello-cli          # → /tmp/hello/video/hello-cli.mp4
```

### Proof of concept: a real open-source tool

[`examples/datacontract-cli`](examples/datacontract-cli/RUNBOOK.md) records a 6-minute demo of datacontract-cli: import a contract from a CSV, test it (15 checks pass), deliver a file with 4 planted problems (4 errors found), catch a breaking change. The runbook, the capture script, narration drafts and the publishing texts are all there.

### In Docker (render on any machine or a rented server)

```bash
docker build -t ekos-witness .                   # WITH_ANIM=0 for a smaller image
docker run --rm -e HOME=/tmp -u "$(id -u):$(id -g)" -v "$PWD/mydemo:/demo" ekos-witness doctor
docker run --rm -e HOME=/tmp -u "$(id -u):$(id -g)" -v "$PWD/mydemo:/demo" ekos-witness narrate steps/01-install
docker run --rm -e HOME=/tmp -u "$(id -u):$(id -g)" -v "$PWD/mydemo:/demo" ekos-witness review
docker run --rm -e HOME=/tmp -u "$(id -u):$(id -g)" -v "$PWD/mydemo:/demo" ekos-witness build --name mydemo
```
Capture happens on the host, next to the software (`bin/witness run STEP OUT 'command'`). Everything after that (terminal shots, web shots with `--network host`, voice, review page, video, animation) runs in the container. The image includes the voice and Whisper weights, so a render needs no network.

## The `witness` command

| | |
|---|---|
| `witness new DIR` | scaffold a demo folder |
| `witness run STEP OUT 'cmd'` | run a command in a pty, keep its coloured output and the command line |
| `witness term-shot OUT.txt 'cmd' PREFIX` | terminal output → 1920×1080 PNGs (auto-fit, split, highlight) |
| `witness web-shot URL OUT.png` | browser screenshot in a persistent profile (logins survive) |
| `witness narrate STEP` | `narration.txt` → `narration.wav`, prints duration and words per minute |
| `witness review` | `manifest.json` + `evidence.json`/`evidence.md` + `review.html` |
| `witness evidence [--verify]` | write or verify the evidence manifest |
| `witness pack OUT.tar.gz` | evidence bundle to publish next to the video |
| `witness build` | the MP4 + soft subtitles (`--burn-subs` to draw them in) |
| `witness anim init / timing / check / still / render / build` | the animated cut |
| `witness doctor`, `witness brand` | checks; the merged brand |

## Brands

Product words and looks are kept out of the code. A brand folder can hold `brand.json` (colours, step label, mascot, voice), `spoken.tsv` (spellings written for the voice, turned back for subtitles: `S Q L → SQL`), `pronunciations.json` (Kokoro phonemes), `aliases.json` (Whisper spellings for animation cues), `brand.css` and `thumbnail.html`. They are merged in this order: `brands/default` → `brands/$BRAND` → `$DEMO/brand`. `brands/ekos` is a worked example.

## Requirements

- ffmpeg with zoompan, xfade and drawtext (libass for burned subtitles)
- Python 3.10–3.12
- `script` (util-linux)
- DejaVu fonts; Ubuntu Mono is optional
- espeak-ng

`setup.sh` installs Playwright with Chromium, Kokoro and, optionally, Whisper and Qwen3-TTS into `~/.local/share/ekos-witness`. `doctor.sh` tells you what's missing.

On Debian/Ubuntu: `sudo apt update && sudo apt install ffmpeg espeak-ng fonts-dejavu-core fonts-ubuntu python3-venv tesseract-ocr libatomic1`

On a machine without a desktop browser stack (a server, a minimal or fresh install), run `./setup.sh --with-deps` instead: it lets Playwright install Chromium's system libraries (needs sudo). `doctor.sh` says so if Chromium does not launch.

## Credits and licences

The code is under [Apache-2.0](LICENSE). It uses these projects, each under its own licence:

- [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0)
- [Whisper](https://github.com/openai/whisper) (MIT)
- [Playwright](https://playwright.dev) (Apache-2.0)
- FFmpeg (LGPL/GPL, depending on your build)
- Nunito and JetBrains Mono fonts (SIL OFL)

Narration produced with this kit is synthetic speech; say so in your video description.

# Animated cut — the "playful explainer" style

First used for a product demo in Nov 2026 (its scenes are in `examples/ekos-ask-your-data/anim-scenes/`). Goal: the same honest, narrated demo,
but followable by non-technical viewers. The narration, numbers and step order never change;
animation only points at what is really on screen and explains it in plain words.

## Setup (per demo)
    DEMO=$DEMO witness anim init                            # copies the kit into $DEMO/anim
    DEMO=$DEMO witness anim timing                          # Whisper word times (CPU, ~3–5 min per step; run 2 workers)
    tesseract steps/<id>/<shot>.png anim/ocr/<id>_<shot> --psm 11 tsv; (cd anim && python3 ocr_lines.py)   # text boxes
    witness anim check <id>                                 # must report 0 issues
    witness anim still <id> --frames-at 3,12                # PNG stills to look at
    witness anim render <id>                                # clip (~1.5–4 min per minute of video)
    witness anim build --name <name>-animated               # same titles, fades, audio, .srt
Each scene is `anim/scenes/<step-id>.html`; start from `examples/hello-cli/anim-scenes/` (small) or
`examples/ekos-ask-your-data/anim-scenes/` (opener, screen, explainer, recap).

## Look
- Background: deep navy radial gradient (#26357a → #0f1730). Font: Nunito 800/900 (Google Fonts), JetBrains Mono for code.
- Palette (default brand; override in `brand.css`): teal #5ee6c0 (the product, success), sun #ffd166 (highlight, numbers), coral #ff6b6b (danger, refused, bugs),
  sky #6ab7ff, violet #b49bff, ink #1b2450 on white cards.
- **Stickers**: rounded pills, 4 px white border, chunky drop shadow, tilted ±2–6°, gentle wobble, pop in with overshoot.
  Short plain words, never jargon: "ledger id = the product's ID card for the table".
- **Cards**: white, 28–34 px radius, ink text. **Big titles**: 70–120 px, weight 900.
- **Mascot** (`I.mascot(size, "happy"|"stern", label?)`; colour and label from brand.json): rounded block with eyes that blink; it is the viewer's guide
  (walks the agenda road, stern when refusing, waves at the end). Own SVG icons only (`lib/icons.js`) — no emoji
  (no colour emoji font), no brand logos.

## Motion vocabulary (`lib/engine.js`, everything is render(t), deterministic)
- Every reveal is cued to the word that names it: `E.cue("phrase", {after, fallback})`. Avoid numbers and product names
  as cues (Whisper writes "156", "Eco's", "SuperSAT"); aliases live in the brand's `aliases.json`. `--check` lists unmatched cues.
- Screen steps (`lib/screen.js`): question typed into the real input (white patch + caret, cursor click, "Enter ⏎"),
  camera glides to the region being talked about (`Scr.camera`), spotlight dims the rest, coloured rings on log rows
  one by one, stickers placed next to rects in screen space (`Scr.note`), confetti on an answer.
- Counters tick up to real numbers; bars grow with overshoot; a ring gauge fills; locks snap shut (`I.lock(…, open)`);
  cards flip found → fixed; a "REFUSED" stamp slams; data rows bounce off a shield ("never sees a row").
- Explainer/slide steps are rebuilt as scenes in 2–4 phases (each `E.show(el, tIn, tOut)`), not shown as static slides.
- Opener: what it is (question → SQL/rows/dashboard), the difference, then an agenda road the mascot walks.
- Closer: recap tiles + mascot + big URL + confetti.

## Rules
- Lower-left title strip is on screen 0.5–4.8 s of each step: keep it clear (`--check` flags it). No strip on 01.
- Only real numbers from the recorded run. A sticker paraphrases what is on screen; it never adds claims.
- Run `--check` (overlaps, off-frame, title strip) on every scene and fix to 0 before rendering.
- Segment length = HEAD 0.6 + narration + TAIL 0.9, same as `make_video.py`, so chapters and subtitles keep their times.
- After rendering, have the user watch and give timestamps; re-render only that scene.

# Publishing kit: descriptions, chapters, thumbnail

Write everything into `$DEMO/video/descriptions.md`. Same honesty rules as the narration:
numbers from the run, no production/scale/price claims, say what is still open.

## Evidence line (every platform)

`witness evidence --verify` must pass first. Put the evidence id and, if you publish it (a GitHub release
asset or gist), the bundle from `witness pack video/<name>-evidence.tar.gz` into the description:

    Recorded with EKOS Witness — every shot is from a real run.
    Evidence: sha256:<first 16 hex of the id> · <link to the bundle>

The full id is also in the MP4 (`ffprobe -show_entries format_tags=comment`).

## Chapters (YouTube)

Compute from the real segment lengths, never from estimates:

```bash
cd $DEMO/video; t=0
for f in $(sed "s/file '//;s/'$//" segments.txt); do
  printf "%d:%02d %s\n" $((${t%.*}/60)) $((${t%.*}%60)) $(basename $f .mp4)
  t=$(python3 -c "print($t+$(ffprobe -v error -show_entries format=duration -of csv=p=0 $f))")
done
```

The first chapter must be `0:00`; YouTube needs ≥ 3 chapters of ≥ 10 s. Use the step titles.

## Per platform

| | Limit | Shape that worked |
|---|---|---|
| YouTube title | 100 chars | product: what it does, generated and verified (full end-to-end demo) |
| YouTube description | 5000 chars | 2-sentence hook · what it is / never does · "What you'll see" bullets with real numbers · stack · chapters · what's open · links · "narration is synthetic (TTS)" · 5–8 hashtags |
| LinkedIn post | ~3000 chars, first 2 lines show before "see more" | strong first line · why it's not just the happy path · 3–4 emoji bullets of behaviours · "recording found bugs, fixed in the open" · stack · links · 4–6 hashtags |
| X single post | 280, a link counts 23 | one sentence of what + 3 behaviours + stack + licence |
| X thread | 280 each | 1/ hook + link · one post per behaviour with its number · last: what's open + repo |

Check lengths with a small script (count links as 23 for X). Leave `[link]` placeholders for the
video URL and say so.

## Thumbnail

`assets/thumbnail.html` is a 1280x720 template (dark palette of the video): brand line, big
2-line headline, a yellow tagline, a tilted terminal window holding a **real crop** from the
demo (the most convincing result, e.g. equal numbers across layers), a sticker stating what it
proves, two pill badges, a stack line. Edit the texts and the `<img>` crop, then:

```bash
ffmpeg -i steps/NN/shot-2.png -vf "crop=W:H:X:Y" video/thumb/crop.png   # tight crop, no prompt line
# render 1280x720 (and dsf=1.5 for 1920x1080) with Playwright from the html file
ffmpeg -i video/thumbnail.png -vf scale=320:-1 small.png   # check legibility at search-result size
```

At 320 px the headline and sticker must still read; table numbers won't, which is fine if the
shape (identical rows) tells the story. YouTube: PNG/JPG under 2 MB.

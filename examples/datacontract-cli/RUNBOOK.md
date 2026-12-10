# Runbook — datacontract-cli demo (EKOS Witness proof of concept)

**Product:** [datacontract-cli](https://github.com/datacontract/datacontract-cli) (MIT): an open-source CLI for data contracts in the ODCS standard.
**Why this one:** the README has no demo video or GIF, the tool is a CLI that runs locally, and its results are pass or fail by nature. That suits an honest recording.
**Audience:** data engineers and analytics engineers who haven't used data contracts yet.
**Length:** about 6 minutes in 9 steps.
**Output:** an MP4 with subtitles, an evidence bundle, a YouTube description, and a note to the maintainers.

The proof of concept was recorded in full while preparing this runbook (datacontract-cli 1.2.12, Python 3.11, Linux). Every result quoted below comes from that run. The voice used was a silent stand-in, so **re-record on your machine with the real voice** and check every number again against your own `FACTS.md`.

A full recording with the real voice (Kokoro `am_michael`) is in [`recording/`](recording/): every step, its commands, outputs, shots with provenance, narration and audio, the review page (`recording/review.html`), the evidence manifest and bundle, subtitles, thumbnail and publishing texts (`recording/video/descriptions.md`). Only the MP4 is not in the repository; it is published on YouTube.

## 1. What is pinned

| | |
|---|---|
| datacontract-cli | `1.2.12`, installed by `record.sh` into its own venv `$WITNESS_HOME/venv-datacontract-1.2.12` with the `duckdb` extra. Override with `DC_VERSION`. |
| Python for the product | 3.10–3.12 (record.sh picks 3.12, then 3.11, then 3.10) |
| Data | `data/make_data.py`, `random.seed(42)`: 200 orders. Identical on every run. |
| Edits | `data/tighten.py` (the data owner's edits) and `data/propose_v2.py` (the producer's v2). Both are scripts, so each edit is reproducible and the diff on screen is the whole change. |
| Terminal | `COLUMNS=128`, prompt `dev@demo:~/orders-contract` |
| Brand | default, plus `brand/spoken.tsv` (CSV, ODCS, `orders.csv`, `1.2.12`, …) |

## 2. Storyboard

Commands marked *setup* run through `witness run`, so they are recorded in the step's `cmd.sh` and appear in the evidence. They are not shown on screen.

| Step | Title | On screen (commands as typed) | Setup (in cmd.sh) | Result in the PoC run |
|---|---|---|---|---|
| 00-title | Data contracts, tested on real data | title card (`cards/title.html`) | — | — |
| 01-data | The data and the tool | `datacontract --version && head -6 orders.csv && wc -l orders.csv` | `make_data.py` (before the step) | version `1.2.12`; `201 orders.csv` (header + 200) |
| 02-import | Import a contract from the CSV | `datacontract import csv --source orders.csv --no-examples --output datacontract.yaml --id orders --owner sales-analytics`; `cat datacontract.yaml` | — | ODCS `v3.2.0`, server `local`/`csv`, 5 required columns, `order_id` unique, amount range inferred from the sample: `7.92`–`492.73` |
| 03-tighten | Tighten it, then lint it | `diff -u --color=always datacontract.imported.yaml datacontract.yaml`; `datacontract lint datacontract.yaml` | `cp …imported.yaml && python3 tighten.py …` | name `Orders`, `active`, status values `placed/shipped/delivered/cancelled`, amount `0`–`10000`, `rowCount > 0`; lint: valid against ODCS v3.2.0 |
| 04-test | Test the contract against the data | `datacontract test datacontract.yaml` | — | **15 checks, all passed** |
| 05-bad | A bad delivery | `sed -n '/# BAD/,/does not allow/p' make_data.py`; `datacontract test datacontract.yaml` (summary on its own frame) | `python3 make_data.py orders.csv bad` | **4 failed**: `order_id` duplicate, `customer_id` missing, `status` invalid (`refunded`), `amount` below 0 |
| 06-breaking | A breaking change, before it ships | `diff -u --color=always datacontract.yaml datacontract-v2.yaml`; `datacontract breaking datacontract.yaml datacontract-v2.yaml 2>&1 \| head -12` | `python3 propose_v2.py …` | `[ 1 Error ] [ 3 Info ]`: ERROR removed `order_date`; INFO added `currency`, added `ordered_at`, version |
| 07-export | Export to SQL and HTML | `datacontract export sql datacontract.yaml --dialect postgres`; web shots of `orders.html` (top, then scrolled to "Schema") | `datacontract export html … --output orders.html` | `CREATE TABLE orders` with 5 `not null` columns; `order_date text` (see §6) |
| 08-recap | What we saw | recap card generated **from the outputs** by record.sh (`cards/recap.template.html`) | — | 15 passed · 4 planted, 4 found · 1 breaking error |

## 3. Record

```bash
cd examples/datacontract-cli
./record.sh ~/demos/datacontract-cli          # ≈1–2 min; installs the pinned CLI on first run
```

This produces `steps/*/` (commands, outputs, shots with provenance sidecars), `FACTS.md` (the numbers parsed from the outputs) and `RUNLOG.md`. `record.sh` also copies the narration drafts from `narration/`.

**Look at every shot** (`steps/*/shot-*.png`) before going on. Check that no frame is nearly empty, that tables aren't cut, and that there's no colour noise.

## 4. Narration

The drafts in `narration/` were written from the PoC run's outputs. They put numbers in digits wherever the screen shows digits, so the evidence check can verify them; numbers spoken in words are **not** checked. Before synthesizing:

1. Compare each draft with its step's `output-*.txt` and with `FACTS.md`. If your run differs (a new CLI version, a different count), change the text, not the facts.
2. Things only words can get wrong: "two hundred orders" (step 01), "five columns", "four rows" — check those by hand.
3. No claims the run didn't show. For example, don't say "used in production by X", and don't say why DuckDB is used unless the screen shows it.
4. Voice: one voice for the whole video. Then:

```bash
export DEMO=~/demos/datacontract-cli
for s in $DEMO/steps/*/; do ../../bin/witness narrate $s; done      # aim for 35–70 s per step
```

## 5. Review, evidence, video

```bash
../../bin/witness review                      # must end with: 0 warning(s)
../../bin/witness build --name datacontract-cli-demo
../../bin/witness evidence --verify
../../bin/witness pack $DEMO/video/datacontract-cli-demo-evidence.tar.gz
```

Spot-check frames at a title strip, the red summary of step 05, and the end. The subtitles must show `orders.csv`, `datacontract.yaml`, `1.2.12`, `SQL` and `ODCS`, not their spoken forms.

The PoC run gave 9 steps and 6 min 18 s with the stand-in voice. The evidence covered 89 files with 0 warnings. The MP4's `comment` tag holds the evidence id.

## 6. Known quirks (keep them honest, don't hide them)

- **`export sql`** types `order_date` as `text`. The CSV import read the column as VARCHAR (with logicalType `date`). The narration of step 07 says so. Don't "fix" it off screen.
- **`breaking` exits with code 1** when it finds an error. That is expected and is the point of the step.
- **The HTML export** loads its scripts (the Mermaid diagram) from a CDN. Record with network access, or the ER diagram shows as plain text. If it does, say so in `note.txt`.
- **The `diff` headers** show the files' timestamps. They are real and change on every run; that's fine.
- **Rich tables** adapt to `COLUMNS`. Keep `COLUMNS=128`, or the Details column wraps more.

## 7. Acceptance checklist

- [ ] `witness review`: 0 warnings, and every shot has provenance
- [ ] every narrated number appears on screen in its step (digits are checked automatically; words by hand)
- [ ] the failures in step 05 are exactly the 4 planted ones, and the screen shows the planting code
- [ ] video length 5–7 min; no frame cut on the left; subtitles show the written forms
- [ ] `witness evidence --verify` passes on the files the video was built from
- [ ] description and the maintainers' note checked against §8 (no claims beyond the run)

## 8. Publishing

**YouTube title:** `datacontract-cli in 6 minutes: import, test, a bad delivery, a breaking change (recorded run)`

**Description (fill in the links; chapter times from `references/publishing.md`):**

```
A recorded walkthrough of datacontract-cli 1.2.12, the open-source CLI for ODCS data contracts:
a contract imported from a CSV, tightened, and tested on real data — then a bad delivery and a
breaking change, caught by the same tool. Nothing staged: every shot is from one run.

What you'll see
• import csv → an ODCS contract with 5 columns
• test: 15 checks passed on the clean file
• a bad delivery with 4 planted problems → 4 errors found
• breaking: renaming a column is 1 error for consumers
• export to Postgres DDL and HTML

Chapters
0:00 …

Tool: https://github.com/datacontract/datacontract-cli
Recorded with EKOS Witness — every shot is from a real run.
Evidence: sha256:<first 16 hex> · <link to the evidence bundle>
Narration is synthetic (TTS).
```

**Note to the maintainers** (GitHub Discussion, async; send after the video is public):

```
Title: A recorded demo video of datacontract-cli (free to use)

Hi! I recorded a 6-minute walkthrough of datacontract-cli 1.2.12: import from CSV, lint, test,
a bad delivery with planted problems, `breaking` on a renamed column, and export to SQL/HTML.
Everything is from one real run; the commands, outputs and hashes are in the evidence bundle.

Video: <YouTube link>
Evidence bundle: <link>

If it is useful, feel free to link or embed it (e.g. in the README) — no strings attached.
If anything in it is wrong or out of date, tell me and I'll re-record it.
```

## 9. Re-recording for a new version

`DC_VERSION=x.y.z ./record.sh …`, then diff `FACTS.md` and every `output-*.txt` against the previous run. Update the narration where the facts changed, and run §5 again. A new video gets a new evidence id, so don't reuse the old bundle.

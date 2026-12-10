# Publishing texts — datacontract-cli demo

Video: `datacontract-cli-demo.mp4` (not in the repo; published on YouTube) · 5:57 · 1920×1080 · soft subtitles in `datacontract-cli-demo.srt`
Evidence id (also in the MP4's `comment` tag): `sha256:0ec182d0efa4075caf2cd887787d7dc3ed18bc3f768988d36b9b75bffcaa3891`
Thumbnail: `thumbnail.png` (1280×720) · `thumbnail-1080.png` (1920×1080)

Chapter times are computed from the real segment lengths (`references/publishing.md`).
The evidence-bundle link works once this folder is pushed to GitHub. Fill in `<YouTube link>` after upload.

## YouTube title (93/100)

datacontract-cli in 6 minutes: import, test, a bad delivery, a breaking change (recorded run)

## YouTube description (1584/5000)

```
A recorded walkthrough of datacontract-cli 1.2.12, the open-source CLI for ODCS data contracts:
a contract imported from a CSV, tightened, and tested on real data — then a bad delivery and a
breaking change, caught by the same tool. Nothing staged: every shot is from one run.

What you'll see
• import csv → an ODCS v3.2.0 contract with 5 columns, from 200 orders in a local CSV
• test: 15 checks passed on the clean file
• a bad delivery with 4 planted problems → 4 errors found (order_id, customer_id, status, amount)
• breaking: renaming a column is 1 error for consumers (plus 3 info changes)
• export to Postgres DDL and to an HTML page

Chapters
0:00 Data contracts, tested on real data
0:39 The data and the tool
1:15 Import a contract from the CSV
2:02 Tighten it, then lint it
2:41 Test the contract against the data
3:13 A bad delivery
3:57 A breaking change, before it ships
4:41 Export to SQL and HTML
5:19 What we saw

What is still open (shown in the video, not fixed off screen)
• export sql types order_date as text: the CSV import read the column as VARCHAR, so the contract needs a fix before that DDL is used.

Tool: https://github.com/datacontract/datacontract-cli (MIT)
Recorded with EKOS Witness — every shot is from a real run: https://github.com/alexeyban/ekos-witness
Evidence: sha256:0ec182d0efa4075c · https://github.com/alexeyban/ekos-witness/raw/main/examples/datacontract-cli/recording/video/datacontract-cli-demo-evidence.tar.gz
Narration is synthetic (TTS, Kokoro).

#datacontracts #dataengineering #dataquality #ODCS #opensource #analyticsengineering
```

## Note to the maintainers (GitHub Discussion, after the video is public)

```
Title: A recorded demo video of datacontract-cli (free to use)

Hi! I recorded a 6-minute walkthrough of datacontract-cli 1.2.12: import from CSV, lint, test,
a bad delivery with planted problems, `breaking` on a renamed column, and export to SQL/HTML.
Everything is from one real run; the commands, outputs and hashes are in the evidence bundle.

Video: <YouTube link>
Evidence bundle: https://github.com/alexeyban/ekos-witness/raw/main/examples/datacontract-cli/recording/video/datacontract-cli-demo-evidence.tar.gz

If it is useful, feel free to link or embed it (e.g. in the README) — no strings attached.
If anything in it is wrong or out of date, tell me and I'll re-record it.
```

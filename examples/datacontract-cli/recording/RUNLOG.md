# Run log

2026-12-10T18:55:58+01:00  created with witness new
2026-12-10T18:55:58+01:00  record.sh start; datacontract-cli 1.2.12; Python 3.11.14; Linux 6.8.0-149-generic
2026-12-10T18:56:21+01:00  record.sh done

## Notes on this take (written 2026-12-10T19:05:53+01:00)
- This is take 2. Take 1 (same day, same pinned versions and seeded data) was complete but its evidence held
  absolute local paths: the title card was rendered from its source outside the demo folder, and the HTML export
  was shot over file://. record.sh now renders the card from its copy in the step and serves work/ on a localhost
  port for the two web shots. The whole demo was re-recorded from step 00 in one pass (one step = one run);
  outputs are identical except diff-header timestamps and check durations.
- Narration drafts changed after take 1's review: 01 no longer says "installed with pip" or "seeded" (neither is
  shown on screen); 06 says "two point zero point zero" (Kokoro read "2.0.0" as "two zero zero", heard as "200");
  brand/pronunciations.json adds YAML, id/ids (I D) and postgres.
- shots.txt weights in 02/03/06 (record.sh `weigh`) give near-empty frames less time — presentation only.
- Checks: witness review 0 warnings (89 files); evidence --verify passed; Whisper base.en on the final MP4:
  WER 1.3 % against the subtitle text; every version number heard correctly.

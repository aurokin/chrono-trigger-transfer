# Handoff

Updated October 16, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- Master holds all work; PRs #1–#4 merged or closed. No emulator sessions running.
- Campaign story transport (`planners/campaign_story.py`, profiles
  `chrono_trigger.{ds,snes}.campaign_experimental`) carries the whole story state of
  any world save. T1 passes on all 27 paired native world saves through `6C`, in both
  directions, onto earliest and latest templates, with exact round trips
  ([record](../docs/implementation/campaign-differential-validation.md)).
- Corpus manifest: `data/sample_corpus.json` (39 pairs, 6 SNES-only to `7B`).
- Milestones: M1 and M3 done; M2 and M4 in progress (corpus stops at `6C`).

## Next, in order

1. **M5 load smoke (T2).** First smoke passed (SNES `6C` → DS pre-fair template:
   exact load, world render, movement; see the differential record). Script the rest
   with the runtime harness
   (`docs/implementation/runtime-harness.md`): boot each converted corpus output,
   load the slot, wait for field control, save, fresh-reload, compare. Start with
   five points (`12`, `3C`, `5A`, `66`, `6C`) in both directions. Budget: 2 hours per
   blocker, then write it down and move on.
2. **M2 corpus past `6C`.** SNES: download the FantasyAnime SRM packs
   (ctsaves-srm.htm, ctsaves-enhasa.htm) into `local-data/corpus/incoming/<source>/`,
   parse them only with the adapters, and add world saves to the manifest as unpaired.
   DS: produce saves with TASVideos DS WIP movies (DeSmuME 0.9.9, stop points from
   Zombor to Lost Sanctum) or one fast playthrough. Each new DS pair extends
   `DERIVED_THROUGH` and the era-bit table in `campaign_story.py`.
3. **M6 field and save-point saves**, then **M7** retire the per-step planners
   (story_crossing windows, Tata/summit/Medal returns) once the campaign profile
   covers their cases.

## Known gaps to watch

- DS era bits past 2300 A.D. (prehistory, Dark Ages, …) are template-owned until
  paired DS saves exist. 0x2166 bits 3–5 are unexplained.
- SNES `0x803..0x815` (Epoch state) is undecoded and template-owned.
- DS-exclusive key items or events in a DS source are refused as ambiguous
  inventory; late DS content will need a policy (M8).

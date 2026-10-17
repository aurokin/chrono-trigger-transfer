# Handoff

Updated October 16, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- Campaign story transport (`planners/campaign_story.py`, profiles
  `chrono_trigger.{ds,snes}.campaign_experimental`) admits world saves through `D6`.
- T1: all 27 paired native world points (`03`–`6C`) both directions, with exact round
  trips ([record](../docs/implementation/campaign-differential-validation.md)).
- T2 (`scripts/campaign_smoke.py`): 34/34 paired cases and 60/60 late cases
  (15 public SNES points `6F`–`D5`, SNES → DS, then the DS game's own save → SNES)
  ([results](../data/campaign_smoke_results.json)).
- DS-only event bits come from both ROMs (`data/ds_only_event_bits.json`) and stay
  template-owned. The DS save count stops at 99; the converter and harness know it.
- Corpus: 39 native pairs plus 82 unpaired SNES saves (42 counters to `D6`).
- No emulator sessions running. Master pushed.

## Next, in order

1. **Native DS world saves past `6C` (M2).** Public DS saves are late field saves
   with DS-only items; the TAS route desyncs on this Mac's arm64 DeSmuME 0.9.9 build
   (`local-data/tools/desmume/`, `local-data/corpus/incoming/tasvideos/`). Options:
   - Install Rosetta (needs the user's approval) and retry the x86_64 build, or run
     the Windows build under Wine.
   - Fill gaps with play: written questions only, e.g. "DS world save at counter
     `7E` with Ayla joined", time-boxed per process.md.
2. **M6 field and save-point saves.** Most public SNES saves are field saves; the
   campaign planner refuses them today.
3. **M7** retire the per-step planners once the campaign profile covers their cases;
   keep their recorded cases as regression tests.
4. **M8 remainder:** DS `0x2056..0x205D` (second world coordinates), the late
   script block, registries and Extras.

## Known gaps to watch

- Late DS-only bytes are checked against public field saves, not native world saves.
- SNES `0x803..0x815` (Epoch state) is undecoded and template-owned.
- DS sources holding DS-exclusive items are refused as ambiguous inventory.

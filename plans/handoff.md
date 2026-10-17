# Handoff

Updated October 16, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- Campaign story transport (`planners/campaign_story.py`, profiles
  `chrono_trigger.{ds,snes}.campaign_experimental`) admits world saves and save-point
  field saves through `D6`.
- T1: 27 native world pairs and 10 native field pairs, both directions
  ([record](../docs/implementation/campaign-differential-validation.md)).
- T2 (`scripts/campaign_smoke.py`, [results](../data/campaign_smoke_results.json)):
  world 34/34 paired + 60/60 late; field 11/12 paired + 42/47 late (all failures
  explained there).
- DS-only event bits from both ROMs stay template-owned; DS save count caps at 99;
  DS field entrances come from `saveconv/data/ds_world_entrances.json`.
- Rosetta 2 is installed. The DS TAS route still desyncs at the first time gate on
  both arm64 and x86_64 DeSmuME 0.9.9 builds. Homebrew Wine casks are disabled
  (Gatekeeper); the reference Windows build would need a Gatekeeper bypass or a VM,
  which needs the user's approval.
- No emulator sessions running. Master pushed.

## Next, in order

1. **Native DS late saves by play (M2):** written questions, time-boxed. First ones:
   - a DS world save at `7E` with Ayla joined (checks `0xD5A` bit 5, `0x2138` bit 3);
   - a DS save during the Blackbird with confiscated gear (empty-gear encoding, M9);
   - a DS save after `D2` (late DS-only bytes on a native world save).
2. **M9 gap:** empty gear slots (DS encoding being researched from the ROMs).
3. **M6:** answered — leaving a field area ignores the DS world copies (T3 at `D2`).
4. **M7:** retire the per-step planners; keep their recorded cases as regression
   tests.
5. **M6 save-point tiles:** Arris Dome and Tyranno Lair save points sit on different
   tiles per platform; converted saves load one step off. Derive a tile table from
   both ROMs' map objects and remap the primary tuple.

## Known gaps to watch

- Late DS-only bytes are checked against public field saves, not native world saves.
- SNES `0x803..0x815` (Epoch state) is undecoded and template-owned.
- DS sources holding DS-exclusive items are refused as ambiguous inventory.
- Arris Dome, Tyranno Lair: save-point tiles differ by platform; converted saves need a step.

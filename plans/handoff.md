# Handoff

Updated October 16, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- Story transport is the campaign profile (`planners/campaign_story.py`,
  `chrono_trigger.{ds,snes}.campaign_experimental`): world saves and save-point field
  saves through `D6`. The per-step story planners were retired (M7, Oct 17).
- T1: 27 native world pairs + 10 field pairs; 100 legacy-profile inputs
  (`test_campaign_legacy_cases.py`). T2: world 34/34 + 60/60 late; field 11/12 + 42/47
  late, every failure explained ([results](../data/campaign_smoke_results.json)).
- Release check reproduces 74 frozen campaign cases (`data/campaign_transport_cases.json`).
- DS-only event bits, save-point tiles (shared), DS empty-gear encoding and the DS
  save-count cap are settled from the ROMs; see the validation record.
- TAS route dropped (desyncs on arm64 and x86_64). No emulators running. Master pushed.

## Next, in order

1. **M9:** Blackbird stash translation is done (T1/T2). Optional T3: recover the gear
   on DS from a converted `CF` save. Then the character-matrix items via T1 diffs.
2. **M8 remainder:** late script block content, registries/Extras (`0x2056..0x205D`
   is inert world-actor scratch: template-owned, nothing reads it).
3. **M10:** default-profile decision (make campaign the recommended story path?),
   operator guide for the campaign profile, declared versions/cores.
4. **Native DS play (written questions, time-boxed)** only if a band or byte matters:
   era bands `6C..7E`, `8D..9F`, `A2..D2` keep the template's bit inside the band.

## Known gaps to watch

- Late DS-only bytes are checked against public field saves, not native world saves.
- SNES `0x803..0x815` (Epoch state) is undecoded and template-owned.
- DS sources holding DS-exclusive items are refused as ambiguous inventory.

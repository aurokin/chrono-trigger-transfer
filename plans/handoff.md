# Handoff

Updated October 17, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- The campaign profiles are the defaults (`chrono_trigger.{ds,snes}.campaign`;
  `*.campaign_experimental` are aliases; `*.default` keeps the template's story).
  They carry world saves and save-point field saves through `D6`.
- T1: 27 native world pairs + 10 field pairs; 100 legacy-profile inputs. T2: world
  34/34 + 60/60 late; field 11/12 + 42/47 late, every failure explained
  ([results](../data/campaign_smoke_results.json)). Release check: 1005 cases pass.
- DS-only items (user decision, Oct 17: "drop, restore on return"): to SNES, bag and
  key items are left out and gear is unequipped with stats recomputed
  (`equipment_stats.py`, `data/equipment_stats.json`, ROM formulas matching every
  corpus save). Each item is a reported, sidecar-captured loss, restored on the return
  to DS. A DS destination keeps its own DS-only bag and key items.
- TAS route dropped. No emulators running. Master pushed.

## Next, in order

1. **M9:** character-matrix items via T1 diffs. Optional T3: recover the Blackbird
   gear on DS from a converted `CF` save.
2. **M8 remainder:** late script block content, registries/Extras (`0x2056..0x205D`
   is inert world-actor scratch: template-owned, nothing reads it).
3. **M10:** declared versions/cores; drop "experimental" wording once story-consumer
   spot checks exist; independent reproduction of the advertised scope.
4. **Native DS play (written questions, time-boxed)** only if a band or byte matters:
   era bands `6C..7E`, `8D..9F`, `A2..D2` keep the template's bit inside the band.

## Known gaps to watch

- Late DS-only bytes are checked against public field saves, not native world saves.
- SNES `0x803..0x815` (Epoch state) is undecoded and template-owned.
- A DS-only item in the Blackbird stash still refuses the conversion.
- SNES → DS overwrites DS-only gear worn by the template's characters unless a sidecar
  re-equips it (could move it into the DS bag instead).
- DS-only consumable and key ID ranges have no upper bound; equipment ranges do.
- Gold Earring and Third Eye stat handling is from ROM code only (no save has them).

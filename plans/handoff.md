# Handoff

Updated October 23, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- All completion milestones (M1–M17) are closed; see `plans/project-completion.md`.
  Play results: `data/playthrough_results.json`.
- Defaults are the campaign profiles (`chrono_trigger.{ds,snes}.campaign`); `*.default`
  keeps the template's story. World saves and save-point field saves through `D6`,
  New Game+ included.
- Done Oct 19–23:
  - M12 (16 story questions), M13 (ending and New Game+ both ways), M14 (Arena, Lost
    Sanctum, all three Vortex dungeons after a round trip).
  - M15: twelve native first-cycle DS saves `6F`–`D6`, each paired with the SNES corpus
    save at the same counter and spot; 51 corpus pairs; T1 473 pass. `D6` needed the
    Black Omen's final Queen and the full Lavos outer shell (ROM: the D6 writers are
    scripts `1CA`–`1CF`); the End of Time bucket alone stays at `D5`.
  - M17: two independent review rounds, 12 confirmed defects fixed.
  - Converter fixes from play and pairs: the DS New Game+ marker `0x1FB` and cycle-start
    regions (`planners/ds_cycle.py`), the DS movie log `0x20AC`, equivalent DS key lists
    keep holes, M17's sidecar/validation/report fixes, and a bound sidecar's `0x1FB`
    deciding the cycle.
  - T1 policy from ROM traces: at save-point field saves, `0x204A`/`0x2050`/
    `0x2052..0x2055` and `0x2129` bit 7 are rewritten by the generic field load and are
    route residue (`data/ds_field_route_residue.json`); `0x2129` bit 0 (New Game+) stays
    exact.
  - Runtime harness: DS sessions run melonDS with the JIT off (the JIT froze scripted
    scenes in #12–#14). M15 sessions `s01`–`s10` predate this; their saves reload clean.
- T0 green at 100% coverage with and without private data (3,575 / 2,488 tests).
  Release check: 98 frozen campaign cases, 1,040 pass, 8 unavailable (missing old
  story-chain fixtures).
- Orchestration: agents ran as GPT-6.1-Sol (high) via T3 `delegate_task` (user's choice;
  on "model at capacity" retry or relaunch on the same model). They write only under
  their own `local-data` dirs and branches; the lead reviews, merges, runs T0 and records.
- No emulators running. Master pushed.

## Next

1. **Release:** the user's call.
2. **Later:** more game versions (battery saves only); the opt-in title "New Game +"
   unlock (`plans/project-completion.md`, "Later: optional features").

## Known gaps to watch

- No T2/T3 play of converted outputs from the new late pairs (`9F`–`D6`); T1 only.
- DS event `0x060` differs at New Game+ start (SNES 00, DS 01); startup/title byte,
  transported as is; effect in play untested.
- #12's secondary location differed from a native SNES run; from play, not traced.
- DS-only Blackbird stash pieces are covered by synthetic tests only.
- Gold Earring and Third Eye stat handling is from ROM code only.
- No native Windows run of the M17 fixes; CI is manual-only.
- 115 generated M17 probe outputs in `local-data/runtime-probe/m17-review` were
  overwritten during the round-2 fixes (findings and hash-listed files intact).

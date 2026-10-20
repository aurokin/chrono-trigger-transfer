# Handoff

Updated October 20, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- Defaults are the campaign profiles (`chrono_trigger.{ds,snes}.campaign`); `*.default`
  keeps the template's story. World saves and save-point field saves through `D6`,
  New Game+ world saves included.
- Milestones M1–M14, M16 and M17 are closed; only M15 (native first-cycle DS late game)
  is open. Status per milestone: `plans/project-completion.md`; play results:
  `data/playthrough_results.json`.
- Done Oct 19–20:
  - M12: all 16 story questions passed. M13: ending and New Game+ both ways; the DS
    cycle marker `0x1FB` and New Game+ start regions are now set for a SNES New Game+
    source (`planners/ds_cycle.py`). The title's "New Game +" unlock is file-level on
    both platforms and stays the template's (opt-in flag listed under "Later").
  - M14: Arena, Lost Sanctum and all three Vortex dungeons pass after a round trip.
  - melonDS DS 1.2.0's JIT froze scripted scenes (#12, #13, #14); the runtime harness
    now creates DS sessions with the JIT off (`core-options.cfg`). Older sessions ran
    with it on.
  - M15 corpus pairs `6F`, `78`, `7B`, `7E`, `88` added (44 pairs); T1 fixes: DS movie
    log `0x20AC` ORs story-proven movies, End of Time world copies are route residue,
    equivalent DS key lists keep their holes.
  - M17: two independent review rounds (GPT-6.1-Sol); 12 confirmed defects fixed
    (`84ee44c`, `884e2e0`): DS-only stack counts, key restore, Arena clock drift,
    SNES save-count wrap, DS record/settings validation, sidecar payload and text
    validation, level range, campaign report claims, plan API parity, and the New Game+
    cycle decision now uses a bound sidecar's own `0x1FB`. Evidence:
    `docs/implementation/m17-review-fixes.md`, `local-data/runtime-probe/m17-*`.
- T0 green at 100% coverage with and without private data (3,518 / 2,488 tests).
  Release check: 84 frozen campaign cases, 1,026 pass, 8 unavailable.
- Orchestration: agents ran as GPT-6.1-Sol (high) via T3 `delegate_task` (user request,
  to save Claude usage). They write only under their own `local-data` dirs and branches;
  the lead reviews, merges, runs T0 and records results.

## Next, in order

1. **M15** (agent may still be running): native DS play continues from
   `local-data/runtime-probe/m15-native-ds/progress.json` RESUME (Oct 20: counter `89`,
   Ozzie beaten, before Magus, `s27/frozen/m15-89-ozzie-cleared.sav`). Targets left:
   `9F`, `AB`, `BD`, `CF`, `D3`, `D5`, `D6`, each at the SNES corpus save's spot, with a
   fresh reload check. Agents stop every few hours; relaunch from RESUME. Add each new
   target to `data/sample_corpus.json` as a pair, run T1, rebuild the release manifest
   (`scripts/build_campaign_manifest.py`).
2. **Later:** more game versions (battery saves only); the opt-in title unlock.
3. **Release:** the user's call.

## Known gaps to watch

- Late DS bytes past `88` rest on the ROM's writers and public New Game+ saves until
  M15's pairs land.
- DS-only Blackbird stash pieces are covered by synthetic tests only.
- DS event `0x060` differs at New Game+ start (SNES 00, DS 01); a startup/title byte,
  transported as is; its effect in play is untested.
- The secondary location in #12 differed from a native SNES run; from play, not traced.
- Gold Earring and Third Eye stat handling is from ROM code only.
- No native Windows run of the M17 fixes; CI is manual-only.

# Handoff

Updated October 24, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- All completion milestones (M1–M18) are closed; see `plans/project-completion.md`.
  Play results: `data/playthrough_results.json`.
- Defaults are the campaign profiles (`chrono_trigger.{ds,snes}.campaign`); `*.default`
  keeps the template's story. World saves and save-point field saves through `D6`,
  New Game+ included.
- Done Oct 19–23:
  - M12 (16 story questions), M13 (ending and New Game+ both ways), M14 (Arena, Lost
    Sanctum, all three Vortex dungeons after a round trip).
  - M15: twelve native first-cycle DS saves `6F`–`D6`, each paired with the SNES corpus
    save at the same counter and spot; 51 corpus pairs; T1 473 pass.
  - M17: two independent review rounds, 12 confirmed defects fixed.
  - M18 (Oct 23): the twelve late pairs smoke both ways (T2 26/26) and ten converted
    late saves were played to the next story point and converted back, all passed:
    eight DS → SNES (`7B`–`D5`), two SNES → DS onto late native DS templates (`CF`,
    `D5`). Blackbird gear recovery is exact on both platforms. Lead re-check of every
    end/returned save: `data/m18_late_play_validation.json`. Converter unchanged.
  - Converter fixes from play and pairs (Oct 19–21): the DS New Game+ marker `0x1FB`
    and cycle-start regions, the DS movie log `0x20AC`, equivalent DS key lists keep
    holes, M17's fixes, a bound sidecar's `0x1FB` deciding the cycle.
  - T1 policy from ROM traces: at save-point field saves, `0x204A`/`0x2050`/
    `0x2052..0x2055` and `0x2129` bit 7 are route residue
    (`data/ds_field_route_residue.json`); `0x2129` bit 0 (New Game+) stays exact.
  - Runtime harness: DS sessions run melonDS with the JIT off; DS `boot` answers a late
    "Load this file?" prompt (late DS files open it after the default Yes input).
- T0 green at 100% coverage with and without private data. Release check: 98 frozen
  campaign cases, 1,040 pass, 8 unavailable (missing old story-chain fixtures).
- Orchestration: agents ran as GPT-6.1-Sol (high) via T3 `delegate_task` (user's choice;
  on "model at capacity" retry or relaunch on the same model). Briefs live with the
  evidence (`local-data/runtime-probe/t3-late-20261023/brief-*.md`). Agents write only
  under their own `local-data` dirs; the lead reviews, re-checks, records and commits.
- Cleanup hardening (Oct 24, branch `t3/runtime-probe-brief-cleanup`): removed three
  test-only helpers and shared byte-range reporting (`0db2bff`); user-facing profile IDs
  unchanged. T0 passes at 100% with and without private data; release stays 1,040/0/8.
  Current runtime/overview guidance corrected. Lead reviews and merges; no push.
  Report in the main checkout: `local-data/runtime-probe/hardening-20261024/cleanup/report.md`.
  One missing legacy inventory capture can be reconstructed from its surviving input
  with the exact recorded hash; seven cases still lack verified full inputs/captures.
  No emulators launched by cleanup.

- User-facing polish (Oct 24, branch `t3/runtime-probe-brief-polish`): DOG-03–06
  fixed: campaign-first guidance, actionable empty source/destination slot errors,
  report file paths/SHA-256, and a validated `.dsv` extraction/explicit-sidecar recipe.
  T0 passes at 100% with/without private data; frozen release: 1,040/0/0, complete.
  Lead reviews and merges; no push. Evidence/report in the main checkout's ignored
  `local-data/runtime-probe/hardening-20261024/polish/`; no emulators launched.

## Next

1. **Release:** the user's call.
2. **Later:** more game versions (battery saves only); the opt-in title "New Game +"
   unlock (`plans/project-completion.md`, "Later: optional features").

## Known gaps to watch

- No native replay with identical inputs for the M18 routes; play was compared with
  native records, controls and reward tables.
- No DS-only item has been in a converted bag during play; the DS-only Blackbird stash
  pieces are covered by synthetic tests only.
- Unexplained but harmless in play: DS `0x2137` (kept from the source, M18 #6), `0x1D1`
  (M18 #1), DS scene local `0x22` 0 → 1 on one boot (M18 #10), Lucca's 1 HP after
  Dalton (M18 #6).
- DS event `0x060` differs at New Game+ start (SNES 00, DS 01); effect in play untested.
- #12's secondary location differed from a native SNES run; from play, not traced.
- Gold Earring and Third Eye stat handling is from ROM code only.
- No native Windows run of the M17 fixes; CI is manual-only.

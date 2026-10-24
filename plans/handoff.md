# Handoff

Updated October 24, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- M1–M22 are closed; M23 (play gaps) is open. See `plans/project-completion.md`.
  Play results: `data/playthrough_results.json`; hardening record:
  `docs/implementation/hardening-validation.md` and `data/hardening_validation.json`.
- Defaults are the campaign profiles (`chrono_trigger.{ds,snes}.campaign`); `*.default`
  keeps the template's story. World saves and save-point field saves through `D6`,
  New Game+ included.
- Oct 23: M18 played ten converted late saves to the next story point and back (all
  passed) and smoked the twelve late pairs both ways (26/26).
- Oct 24, hardening round (agents on GPT-6.1-Sol high; lead fixes and merges):
  - Converter fixes, each with a failing-before regression test: campaign DS → SNES
    keeps the DS bag order (`8ba92dc`); DS `0x2137` bit 7 Blackbird latch cleared
    outside counters `CF`–`D1` (`be2d178`); a first-cycle sidecar captures its `00`
    cycle marker, with a New Game+ latch in the returning save still winning
    (`0f17c86`); each platform's own derived stats where the caps differ, Third Eye
    evade (`c629a1d`).
  - User-facing: current report scope (`4da209c`); campaign-first operator guide and
    README, empty-slot refusals with role/slot/fix, report file paths + SHA-256, `.dsv`
    return recipe (merge `1cc3b7d`).
  - Cleanup (merge `bd671c4`); lost story-chain reload cases archived (`fe7f2ac`).
  - No rule needed: `0x1D1`, DS scene local decimal 22, `0x060`, #12's location.
  - Play: DS-only bag/gear round trip and battles; Gold Earring and Third Eye both ways.
- T0 green at 100% coverage with and without private data (3,609 / 2,521 tests).
  Release check: 98 frozen campaign cases, 1,040 pass, 0 fail, 0 unavailable, complete.
- Runtime harness: DS sessions run melonDS with the JIT off; DS `boot` answers a late
  "Load this file?" prompt.
- Orchestration: agents run as GPT-6.1-Sol (high) via T3 `delegate_task` (user's choice;
  on "model at capacity" retry or relaunch on the same model). Briefs live with the
  evidence (`local-data/runtime-probe/*/brief-*.md`). Agents write only under their own
  `local-data` dirs or their own worktree branch; the lead reviews, re-checks, fixes,
  records and commits.

## In flight

- P1b (M23): DS-only gear worn through the Blackbird confiscation, from the A2
  checkpoint `hardening-20261024/p1/pre-blackbird-all/frozen/skyway-a2.sav`, both
  platforms; and a fresh first-cycle sidecar returned onto a New Game+ DS file in play.
  Brief: `local-data/runtime-probe/hardening-20261024/brief-p1b.md`, ports 55800–55809.

## Next

1. Close M23 from P1b's result.
2. **Release:** the user's call.
3. **Later:** more game versions (battery saves only); the opt-in title "New Game +"
   unlock (`plans/project-completion.md`, "Later: optional features").

## Known gaps to watch

- No native replay with identical inputs for the M18 routes.
- Uncapped Gold Earring bonus and Third Eye dodge rate in battle not played.
- New Game+ title screen and later opening with `0x060=00` not played.
- Reports record absolute file paths (shared reports reveal home folder names).
- No native Windows run of recent fixes; CI is manual-only.

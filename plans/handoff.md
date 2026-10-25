# Handoff

Updated October 24, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- All milestones M1–M23 are closed. See `plans/project-completion.md`.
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
    evade (`c629a1d`); DS-only Blackbird stash pieces recovered on SNES also return to
    the DS bag (`03c5e28`, found in play by P1b).
  - User-facing: current report scope (`4da209c`); campaign-first operator guide and
    README, empty-slot refusals with role/slot/fix, report file paths + SHA-256, `.dsv`
    return recipe (merge `1cc3b7d`).
  - Cleanup (merge `bd671c4`); lost story-chain reload cases archived (`fe7f2ac`).
  - No rule needed: `0x1D1`, DS scene local decimal 22, `0x060`, #12's location.
  - Play: DS-only bag/gear round trip and battles; DS recovery after a round trip; a
    fresh first-cycle sidecar onto a New Game+ file; Gold Earring and Third Eye both ways.
- T0 green at 100% coverage with and without private data (3,609 / 2,521 tests).
  Release check: 98 frozen campaign cases, 1,040 pass, 0 fail, 0 unavailable, complete.
- Runtime harness: DS sessions run melonDS with the JIT off; DS `boot` answers a late
  "Load this file?" prompt.
- Orchestration: agents run as GPT-6.1-Sol (high) via T3 `delegate_task` (user's choice;
  on "model at capacity" retry or relaunch on the same model). Briefs live with the
  evidence (`local-data/runtime-probe/*/brief-*.md`). Agents write only under their own
  `local-data` dirs or their own worktree branch; the lead reviews, re-checks, fixes,
  records and commits.

- Release cleanup pass 2: `e2515d2` shares character/stat, report-payload and DS-analysis
  helpers; removes unused compatibility parsers, types and constants. Added the
  Blackbird template-flag fallback test missing from the baseline coverage. Frozen
  release summary unchanged (1,040 pass, complete). Docs now index M15/M17/M18/M19–M23
  evidence and distinguish historical player-state profiles from campaign defaults.
  Report: `local-data/runtime-probe/release-20261024/cleanup/report.md`; no profile IDs removed.

## Next

1. **Release:** the user's call.
2. **Later:** more game versions (battery saves only); the opt-in title "New Game +"
   unlock (`plans/project-completion.md`, "Later: optional features").

## Known gaps to watch

- No native replay with identical inputs for the M18 routes.
- Returned Blackbird stash pieces were checked in the DS bag at boot; equipping them
  from the bag was not played.
- Uncapped Gold Earring bonus and Third Eye dodge rate in battle not played.
- New Game+ title screen and later opening with `0x060=00` not played.
- Reports record absolute file paths; the user is fine with that for now (Oct 24) and
  may ask to clean it up later.
- No native Windows run of recent fixes; CI is manual-only.

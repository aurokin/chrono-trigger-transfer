# Handoff

Updated October 16, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- Master holds all agent work. PRs #1–#3 are merged; PR #4's evidence records
  were imported and its handoff archived. No other branch carries unmerged code.
- 3,502 tests pass; ruff, basedpyright and xenon are clean.
- No emulator sessions are running. Earlier converted summit ascents were
  abandoned mid-play; they will not be resumed (superseded by M4).

## Current milestone: M2 corpus → M3 differential harness

1. Write `data/sample_corpus.json` from the native world saves already on disk.
   Paired saves exist at counters `03 08 12 15 1C 21 27 2D`
   (`local-data/runtime-probe/early-arc-20260928/`, `fair-history*/`), `2E`–`5A`
   (`campaign-denadoro-20260930/{snes-agent/sNN,ds-agent/dNN}/frozen/`), `5D`
   (`native-tata-control-20261007/`), `60`, `66`, `69`
   (`native-denadoro-summit-20261008/`) and `6C`. SNES-only: `4C`, `6D`–`7B`
   (`native-melchior-exam-20261011/`). Unpaired public DS: `7E 84 8D 9F A2 D2
   D5 D6` under `local-data/saves/`. Beware: `saves/melonDS DS/*.srm` are DS files.
2. Late SNES saves: FantasyAnime SRM packs (ctsaves-srm.htm, ctsaves-enhasa.htm)
   cover the whole game. Download into `local-data/corpus/incoming/<source>/`.
3. Late DS saves: none public across the story. Options are TASVideos DS WIP
   movies (DeSmuME 0.9.9, stop points Zombor through Lost Sanctum) or one fast
   playthrough. Decide after M3 shows how much the DS-only block matters.
4. M3: for each pair, convert onto an older template of the other platform and
   diff the result against the native counterpart. Classify every difference.

## Design inputs for M4

- Event buffer: SNES `0x603`, DS `0x228`, 512 B, same indices. Excluded:
  `0x14C 0x1EC 0x1EE`. Scene bytes `0x1CF&80 0x1ED 0x197 0x0F3&08 0x058&18
  0x05C&0F` are pinned by save kind (`src/saveconv/data/story_admission_table.json`).
- Locations: SNES `0x5F3/0x5F8/0x5FD` stride 5; DS `0x428/0x42E/0x434` stride 6.
- Roster/joined: SNES `0x580`/`0x5AF`, DS `0xD38`/`0xD41`. Keys map by ID.
- DS-only: world copies `0x2052..0x2055`, modes `0x204A 0x2050 0x2129`, era mask
  `0x2138`, script flags `0x2166`, join bytes `0xD5A 0x20AE`, tech registry.
- Overlaps: tech planner owns `0x1E0`; household/currency planners own
  `0x052..0x05F`. Campaign profiles must take over or exclude those groups.
- Reuse: `return_guards.output_story_failures`, `story_crossing.crossing_plan`,
  `transport_validation.py`, census `delta_simulation`.

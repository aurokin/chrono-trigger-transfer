# M17 independent review fixes

October 20, 2026. [Machine-readable record](../../data/m17_review_fixes.json).
The original review stays under ignored `local-data/runtime-probe/m17-review/`;
replays, before/after results and logs are in the sibling `m17-fixes/` directory.

- **R1:** returning DS-only stacks take the captured source count, including when
  the template already holds the item. The native 99→1 reproduction now returns 99.
- **R2:** a missing captured key can fill a campaign key-list hole without moving
  equivalent entries or changing their flags. Native key `501D` returns in required mode.
- **R3:** Arena timestamps use the final restored clock. Five immediate round trips
  at clock 400000 retain training start/end 399977/400577; elapsed play still shifts them.
- **R4:** a wrapped SNES save count remains consistent with continuation when its
  clock has not regressed. Ignored sidecars name their reason in stderr and JSON.
- **R5:** selected DS sources/templates require native adventure type and length;
  the full settings record must exist. Empty sources refuse on both platforms.
- **R6:** restoration validates payload types, native IDs/counts, equipment ranges,
  exact history hex and Unicode. DS-only captures require DS origin. Invalid discovered
  input warns in auto mode; required or explicit input refuses. Arena arithmetic that
  would exceed u32 also refuses cleanly. Consumable/key last indices are `2A`/`2C`,
  from the native primary-table spans; the JSON records addresses and hashes.
- **R7:** levels outside 1..99 refuse before stat derivation. The reviewer's seed
  `0x17102026`, 2,000-input sweep now has zero uncaught exceptions (previously 46).
- **R8:** campaign reports remove preservation claims for carried world, resources,
  keys and party. Every listed preserved field is checked against unchanged output bytes.
- **R9:** public direction planning and execution share campaign, restoration and
  displaced-gear steps. Every profile is compared; native campaign pairs match output
  bytes both ways. Missing native context refuses rather than yielding a partial campaign.

Each finding has a focused regression. T0 passes at 100% coverage with private
data (3,486 passed, five skipped) and without it (2,457 passed, 1,034 skipped).
Ruff, basedpyright and Xenon pass.
The release check passes 1,026 cases; eight old story-chain cases remain unavailable.
All 84 frozen campaign outputs match, so no manifest hashes were rebuilt.

These are offline byte, report, native-reader and robustness checks. No new emulator
load, save or gameplay session was run; gameplay consequences were not reverified.


## Round 2

Review: `local-data/runtime-probe/m17-review2/findings.{md,json}`. New probe outputs,
before/after reproductions and logs stay under `local-data/runtime-probe/m17-fixes2/`.

- **R2-01:** a bound capture's full `0x1FB` overrides template and M13-derived cycle
  values. Within a matching template cycle, history still ORs and progress replaces.
  Across cycles, every captured cycle-reset region replaces the template's owned bits;
  the report explicitly names adoption of the captured cycle. The native `22851 →
  fair_pre SNES → fair_pre DS` reproduction now has zero differing bytes in all four
  regions (previously 1,529 minimap / 13 registry / 49 Arena / 31 DS-area bytes), marker
  `4F`, species 3 and area stage 2. Same-cycle returns remain exact. A focused lineage
  test verifies that the SNES New Game+ clock reset rejects a pre-start capture.
- **R2-02:** parsing restricts lineage to the nine known counters and non-negative
  integers, and rejects malformed Unicode anywhere in the input, including metadata
  keys and optional story records. Auto discovery warns and ignores it; required or
  explicit input refuses cleanly. Staged JSON reports escape unencodable input text.
  The Unicode reproduction previously crashed in both directions with reports; now
  auto/off succeed, required/explicit exit 2, and no case has a traceback.
- **R2-03:** name captures validate both native representations: original platform
  glyph encoding, byte/glyph capacity and absence of embedded terminators. Restoration
  also rejects NUL independently. The `A\0B` reproduction previously claimed restored
  while writing `A`; now auto retains Crono with an ignored-input warning, required
  refuses, and off retains Crono. Tests also cover unsupported glyphs and overlong names
  on both platforms.

Round-2 T0 passes: Ruff, basedpyright, Xenon C/B/A; 3,518 tests with private data and
2,488 without it, both at 100% branch coverage (five / 1,035 skips respectively).
The regression replays include 375 variations, 116 malformed/mode cases, 16 cycle
combinations, all-profile byte preservation and 4,000 mutations without an exception.
An auxiliary replay initially rewrote generated CLI artifacts in the prior review
directory; the corrected rerun and the affected-path audit are recorded in `results.md`.

The release check remains 1,026 pass, zero failures, eight unavailable; all 84 frozen
campaign outputs match, with no output revisions or manifest rebuilds. No emulator
load, save or gameplay session was run for round 2.

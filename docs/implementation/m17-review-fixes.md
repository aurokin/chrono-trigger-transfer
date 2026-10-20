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

# M18 native identical-input replay — partial

October 25, 2026. [Question](../../plans/playthroughs.md#m18-native-identical-input-replay-october-25) ·
[Evidence](../../data/m18_native_replay.json).
Scratch: `local-data/runtime-probe/pending-20261025/m18-replay/` in the main checkout.

**The full-route replay gap remains open.** Four native/converted pairs received
identical button/frame scripts. Comparable segments were saved in game and
reloaded fresh; no full route completed. No converter defect was established.
Conversion code is unchanged.

| Route | Destination | Comparable segment |
|---|---|---|
| #5 `BD → CF` | SNES | Ocean Palace opening, `BD → C3`, save-point save |
| #6 `CF → D3` | SNES | Blackbird lookout and return to cell, `CF` |
| #7 `D3 → D5` | SNES | Epoch to End of Time, `D3 → D4`, before Time Egg |
| #9 `CF → D3` | DS | Blackbird lookout and return to cell, `CF` |

**Method.** Starts are paired corpus slots `srm_ocean_palace_s1`,
`srm_crono_gone_s1`, and `enhasa_thetimeegg_s1`. Independent party, stats, bag,
gold and history differences were retained, not attributed to platform or RNG.
Public SNES files select slot 3: scratch copies change only title-selection byte
`0x1FE0` to select slot 1; every native slot byte remains exact. Wrong-slot
attempts were preserved and excluded. DS JIT is disabled. JSON records scripts,
frames, hashes, regions and end saves.

**Matched results.** #5 writes counter `BD → C3`. Both #6 and #9 write
`0x0AF:40→60`, `0x0B3:00→40`. #7 reaches `D4` with matching story writes,
retaining the native low bit of `0x0CC` while both set bits `06`. Remaining event
differences are unchanged inherited bytes. Actor-local differences reproduce the
active party. Bags, keys, gold and parties stay each run's own.

All eight endpoints have valid checksums, unchanged unselected slots, qualified
save counts, and bags/events matching end RAM. Fresh reload identity passes.
Strict checker failures are retained: SNES tertiary-position normalization and
DS character/local/position rewrites occur identically in native and converted
controls. They are not counted as unqualified passes.

**Unresolved continuation.** After #7's common checkpoint, the same additional
422 steps give the converted run the Time Egg and a save. Native ends elsewhere,
receives no new item, and fails freeze: `save count is 50, expected 51`.
Events `0x07C`, `0x0D8`, `0x1CF`, `0x1ED` differ. The causal history flag,
actor collision or NPC timing is unresolved; no converter defect is established.
The earlier common saves supply the qualified comparison.

The [Time Egg follow-up](time-egg-divergence-validation.md) resolves this
continuation: neither D3 input already holds the Egg. Different active parties
select different Gaspar dialogue, and the fixed script subsequently misses the
native award interaction and save point. Clean roster-only interventions swap
the result; no converter defect was found. The full-route gap remains open.

A #9 extension restores Marle's four pieces exactly from each own stash, then
enters a guard battle with different commands selected for different parties.
RAM is captured; no post-battle save/reload qualifies it. #5's extension reaches
map `196` alike, without establishing a battle.

**Unverified.** Full Ocean Palace/death/confiscation, Blackbird recovery/bosses,
Death Peak/Spawns/revival, and RNG causality. Other routes (#1–4, #8, #10) were
not attempted. T0 passes: ruff, basedpyright, xenon; private tests **4,191 passed /
5 skipped**, absent-private **2,885 / 1,311**, both **100% coverage**, real exit
codes. No release check for this evidence-only change. All 29 sessions are
stopped and retained; assigned ports are free.

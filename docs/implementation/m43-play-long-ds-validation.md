# M43 LONG-DS continuous play: through 7E

November 15, 2026. **Incomplete; no ending or full-route pass.** Question
`LONG-DS` in [playthroughs](../../plans/playthroughs.md). Conversion base
`8e33727aaea6939a7a8f6455a621fe34f6e33090`; relay harness `4eab1b6`;
branch `t3/audit-long-ds-playthrough`. No conversion code changed.

Native SNES `mel6C` was converted once onto earliest DS `fair_pre`, slot 1,
with default campaign/profile/policy and automatic sidecar handling. The
continuous lineage resumes its own game-written saves; conversion never advances it.
Forward, baseline return and every checkpoint return exit 0 with no losses.
All private sessions, frozen saves, reports, sidecars and input logs remain under
`local-data/runtime-probe/audit-20261115/play-long-ds/` in the main checkout.

| Counter | Save SHA-256 prefix | Return exit / losses | Changed return-slot bytes |
|---|---|---|---|
| 6F (prior runner) | 55ca84fe | 0 / none | 104 |
| 78 | da113366 | 0 / none | 41 |
| 7B | 41564af7 | 0 / none | 15 |
| 7D | aba980a5 | 0 / none | 175 |
| 7E | 86fab605 | 0 / none | 55 |

Each checkpoint is an in-game save, accepted freeze, fresh-process reload,
and return onto the original SNES source with the original sidecar. Returned
canonical shared events, all three locations, roster, joined mask and keys equal the played save. Reloads
at world checkpoints match every mapped region except the eight documented DS
character clears (7,26,27,94,95,103,122,123), checked individually. The first
`7E` field reload additionally clears five scene-local bytes and copies the primary
(24,22) into the tertiary tuple (previously 12,12). Fresh native first-save 7E
control `native-eot01` reproduced those exact five local clears and two coordinate
changes, confirming the documented native field-load rule. Full hashes and diffs are in the [JSON result](../../data/playthrough_results.json) and private `checkpoint-*-diff.json` records.

Relay 2 completed Ioka's feast/red-rock contest, Ayla's recruitment (`78`),
Kino (`7B`), Forest Maze and Reptite Lair battles, Nizbel, Gate Key recovery,
and Ayla's departure (`7D`). The Mystic Mountains return and End of Time save reached `7E`.

The eight source/native event residuals at `6C` remain unchanged through `7E`:
004,011,013,051,054,055,058,A4. Per the relay brief these are pre-existing
source-pair variance; meanings of 011/013/A4 remain unassigned. The new
`0x1D1&0x10` difference is Hunting Range route-local state: native M15 first set
it during its optional Hunting Range visit, which this lineage skipped.
Both ROMs' script `0x8A` contains its writer (SNES map `0x123`, set offsets
`0x480`/`0x47D` respectively). Unconverted native control `native-hunt01` reproduced
00→10 by entering and waiting without battle; a normal world save and fresh
reload (`native-hunt02`) retained 10. No new unexplained event residual or
converter defect is established. Player stats, gear, names, inventory and
tech differences reflect independent histories and observed play; full diffs
remain private. Blank/spaced names were already present in the SNES source.

Operator variance: menu/navigation retries, a refused 7B save and an accidental
double save (refused branch retained; accepted 78 replay resumed), heavy item use,
one mistargeted Lightning, and Marle's Nizbel KO. The game returned her at 1 HP;
a Shelter restored the active Crono/Marle/Lucca party before 7D. Battle speed
changed 5→3 and messages 5→1, retaining Wait mode. The DS minimap rendered normally.

Owned relay sessions and native controls are stopped; UDP 56010/56011 are free.
T0 exited 0: 4,631 passed/5 skipped with private data, 3,322 passed/1,314 skipped
without; both 100% coverage, lint/types/complexity pass. Release-check rerun is unnecessary because
conversion code is unchanged. Later required counters, final Lavos/credits,
New Game+, Arena, and bestiary/treasure-menu checks remain unverified. Sessions
and exact resume commands are recorded in private `progress.json`/`stop-note.md`.

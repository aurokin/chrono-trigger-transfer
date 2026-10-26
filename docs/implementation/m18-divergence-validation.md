# M18 divergence validation

October 26, 2026. [Question](../../plans/playthroughs.md#m18-div--blackbird-flag-and-restock-selection-october-26) ·
[Evidence](../../data/m18_divergence.json). Scratch:
`local-data/runtime-probe/pending-20261025/div/` in the main checkout.

**Two control/input differences; no converter defect established.** These findings
explain the two M18R2 divergences. They do not close its full-route replay gap.
Conversion code and frozen release cases are unchanged.

**#9, Blackbird `0B6`.** This is Lucca's gear-confiscated flag: DS script `10D`,
object 8/function 0, sets it at `5D1` when character 2 is active. The three gear
chests clear the flag belonging to their stored owner: `117` reads `0C7`, `116`
reads `0C8`, and `10F` reads `0C9`; owner 2 clears `0B6` at offsets `355`, `2E4`
and `392`, respectively. All offsets are within the unpacked Atel files. The
645-script census found these four direct writes and no direct event-read
opcode for `0B6`; 25 function spans do not decode completely, so this is not an
exhaustive engine-reader claim.

The native DS save was confiscated with Marle/Ayla/Lucca (`0C7..0C9=1,5,2`).
M18R2 changed its active roster to Marle/Lucca/Robo but retained those owners and
stashes. The converted file correctly carries the SNES source's `1,2,3` owners.
The second chest therefore restores Ayla on native and Lucca on converted.
`confiscation_stash.py` translates `0BB..0C6` and the DS weapon/accessory block;
it does not translate `0C7..0C9`. Campaign story carries those IDs directly.
The DS-only latch at slot `2137` is `80` in both files; history/sidecar handling
neither substitutes the chest owner nor causes this transition.

Two original-input controls replay 1,556 identical steps through frame 33,957;
only the edited owner clears `0B6`. M18R2 native play clears it at the third chest
(`all-gear-r2`, frame 52,838), where `0C9=2`; this is ordinary native behavior.
The causal control changes only absolute DS byte `318:05→02` (event `0C8`)
and checksum byte `28:E8→E5`, with no recovery-latch reset or memory edits.
Earlier scratch attempts that rearmed a recovered chest are retained and excluded
from the primary proof. Matching rosters after confiscation is insufficient;
future controls must also match the confiscated party/owner history.

Native then saves at frame 40,964, byte-identical to M18R2. The edited lane
misses the cell entrance under that continuation; additional ordinary navigation
and menu inputs produce its game-written save. Both fresh loads retain all
512 event bytes, including the predicted `0B6=01/00`. Strict reload checks remain
false for eight character and three tertiary-position byte rewrites in each;
JSON lists every difference.
The unsuccessful saves and premature reload attempt are retained and excluded
from the final persistence checks.

**#7, shop selection.** Both files enter the same shop: SNES stock row 9 at
`CC2CDF`, starting with Star Sword and containing Full Tonic at index 10 and
Shelter at index 13. The ROM clears buy/sell cursors at `C2DAE1`; `C2D59D..D5AB`
refuses quantity selection when owned plus equipped count reaches 99. Native
already has 99 Full Tonics and 99 Shelters; converted has neither, matching its
DS source. The same A is refused on native and opens quantity selection on
converted; subsequent fixed inputs act in different menu states.

Four fresh identical 267-token restock replays reproduce and reverse the outcome:
native buys one Star Sword for 25,000G; converted buys 50 Full Tonics and 20
Shelters for 38,000G. Changing only native counts `102` and `109` from 99 to 1
plus its selected checksum makes it buy the same 50/20 (ending at 51/21).
Adding stacks of 99 at converted empty bag entries `2A/2B` and quantities
`12A/12B`, plus its selected checksum, makes it buy the Star Sword. Each keeps
its own gold, occupied bag order, menu settings, roster and story. Thus neither
a missing saved cursor nor a changed stock list is needed to explain the result.
All four game-written restock saves fresh-load with every mapped region exact.
Future timed restocks need matching capacities or menu-state predicates.

**Validation and limits.** T0: ruff, basedpyright and xenon pass; private tests
**4,220 passed / 5 skipped**, absent-private **2,913 / 1,312**, both **100%
coverage**, real exit codes 0. No release check was needed for evidence-only
changes. Full Blackbird/Magus and Death Peak/revival replays remain unverified;
these isolated controls do not establish identical whole-route gameplay.

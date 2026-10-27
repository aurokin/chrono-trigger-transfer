# Steam M39A unknown residuals

October 27, 2026. **All 258 original residuals are accounted for; 30 remain
semantically unknown.** [Evidence](../../data/steam_unknowns.json) preserves each
point, path and value without rewriting the original corpus. Offline reproduction
verifies all **34,062 comparisons**, including 1,322 total residuals, across the
21 hashed pairs; distributions also cover 44 hashed archives and 82 checksum-valid
DS corpus slots. Private reproducers and code observations remain in the main
checkout's `local-data/runtime-probe/pending-20261025/steam-unk/`.

**Magus (21 residuals):** Steam's executable initializes level 37, total EXP
97,780 and remaining EXP **7,940** (`4B8CBB/4B8CC5/4B8CD9`). Its 100-entry u32
EXP table at virtual `799250` equals the recorded DS u16 table entry for entry;
`XP[37]=7940`, `XP[40]=9200`. The common Steam level-up routine reads remaining
EXP at runtime record `+9C`, subtracts the award and loads the new level's table
entry (`4B8ED9..4B8F3A`). DS retains its old **9,200** join-template value, also
present before battle. This is a native initialization difference, not a new
EXP curve. Why the old template used the level-40 threshold is unestablished.
Carry remaining EXP with level and total EXP; do not recompute either counter.

**Organ:** native `cathedral15 → organ15`, at unchanged counter `15`, changes
only event `FF:00→10` across all 512 event bytes, then agrees with DS. DS script
`B1`, object 13/function 1, sets bit `10` at `6C5`; its passage consumer tests
that bit. M38C already traversed the converted open passage and saved/reloaded
on Steam. Later `1E` versus `16` differs at bit `08`, a separate Cathedral
switch state (DS script `B3`, object 46). The organ boolean is confirmed;
the rest of `FF` remains provisional.

**196 residuals have DS correspondences**, with Steam consumer parity still
qualified: fair facts `54/55` (38), guilty tally `51` (12), inn-return bytes
`166/168/16A/16C` (60), Cathedral `FE/FF` (31), chest flags (43), and prison
loot/interaction state `198/19B` (12). The chest record identifies every differing
bit's map and tile; all 513 shared DS/SNES treasure indices agree. DS script
accesses and native Steam intervals support these classifications. They do not
prove identical inputs, every Steam consumer, or an isolated cause for each bit.

**11 concern runtime/save context:** mixed field/world mode and occupancy (5),
extended-script bit `80` (5), and song-transition latch `1ED` (1). DS clears
extended bit `80` before initial field dispatch and uses it for an input-wait
handshake. It is absent from all 21 native Steam pairs and 44 archives, whose
byte values are only `00/01`. Steam's corresponding consumer remains unknown;
this observation supplies no normalization rule or native field-load acceptance.

**30 remain unknown:** prison state `190/191/199` (29) and Factory console
`58&20` (1). DS access sites and distributions are recorded; their individual
meanings or Steam causal equivalence remain unproven. They are not discarded
as scratch. Opaque bytes outside the enumerated comparison remain unassessed.

The adapter confirms next-level EXP's field meaning and adds the read-only
`cathedral_organ_passage_open` observation. Tests distinguish other switch bits,
reject writes through that observation, and carry both native EXP values in
both directions. No planner ownership or gate changes; Steam stays outside
CLI/browser/registered profiles and frozen release scenarios.

T0 exits **0**: ruff, basedpyright, xenon; private pytest **4,317 passed, 5 skipped**;
absent-private **3,010 passed, 1,312 skipped**, both **100% line/branch coverage**.
Release check **1,040/1,040**, `passed`/`complete` true; no frozen-case changes.

Unverified: new native converted-output acceptance, Steam jury/chest/inn/console
consumers, Magus recruitment and future progression, later campaign, NG+/vehicles,
opaque locals, global/container state and Cloud behavior. No game, emulator or
remote Steam session ran; no cipher material is recorded.

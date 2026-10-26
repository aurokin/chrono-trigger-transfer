# Steam M38C — early story continuation and item correspondence

October 26, 2026. **One early DS → Steam continuation passed native play,
save and fresh-process reload. M38 cannot close.**
[JSON evidence](../../data/steam_m38c_validation.json) records the complete item
candidate table, archive comparisons, native byte differences and cleanup proof.
Private artifacts: main checkout's `local-data/runtime-probe/pending-20261025/steam-m38c/`
and herb's `~/workspace/ct-m37/m38c-20261026/`.

The adapter exposes provisional story observations in canonical
`progress.story_state`: event/counter window, extended script state, era/reveal,
NG+ latch, roster/joined and loader/vehicle candidates. All **44 archived saves**
match the existing DS era/reveal derivations and NG+ latch relation. Comparing
82 checksum-valid DS corpus slots, all 38 Steam archives with a counter within
one step prefer the `0x201` event alignment over every ±8-byte control. These
independent plays are **not paired T1**. General event consumers, late scripts,
party availability and Epoch semantics remain provisional. Steam's packed Epoch
X starts at `0x1E20+δ`; do not mistake it for DS's `0x205E` vehicle selector.

The provisional item rule is **Steam ID = DS category-prefixed ID**, followed
by the existing DS/SNES crosswalk. The JSON lists 341 candidate indices, including
unused/dummy entries with no identity claim. Archives contain 190 distinct bag
IDs, including DS-extension gear/items that SNES lacks. Fourteen identities have
sampled native menu evidence, covering weapons, armor, helmets, accessories,
consumables and a key item. No Steam-only item or DS item absent from Steam is
established; absence from an archive proves neither. General effects and all
extension identities still need controls. Arena/history, unmapped items and
unrepresentable names remain sidecar candidates; no Steam sidecar is implemented.

The internal `directions.ds_to_steam_experimental.convert_ds_to_steam` returns a
reviewable `ConversionPlan` and one logical-slot output, without file I/O. Its
separate planner and writer marker own enumerated fields only. Source/template
must be first-cycle counters `03..21`, with no vehicles or exclusive event state.
Source checksum/record, inventory, party, tech counts and all seven characters'
gear/base/effective-stat coherence are checked. Exclusive items, opaque DS bag
flags, Arena/selector state, non-ASCII names after disclosed width normalization,
individual name-length changes and resource overflow refuse output. Save-point
field inputs require identical unowned locals; their loader bytes have generated
tests only. Locals, event scratch, Arena script bytes, gaps and resource upper
bytes remain exact. CLI, browser, registered profiles and release cases stay unchanged.

**STEAM-M38C:** native DS corpus `post_organ`, SHA-256 `723e04e6…`, slot 1,
counter `15`, world `1F1` at `(25,35)`, was planned into STEAM-M38B's retained
native-200 slot 2 template. Only `save_01.bin` changed during installation;
meta/common and every other file stayed exact. The game displayed “A Vanished
Princess,” Middle Ages, Crono/Lucca/Frog, matching levels/HP/MP and **419 G**.
All three equipment menus matched source gear and effective stats, including
Crono Attack 13/Defense 19; bag showed Wooden Sword ×1, Potion ×18 and Pendant ×1.
The party entered the Cathedral, traversed the already-open organ passage into
the dungeon entrance, returned to the world, saved slot 2 and loaded it in a
fresh game process to field control and the matching party/resource menu.

The 92 converter-changed logical bytes are all explicitly planned. The native
save changed 37 bytes: time `3457→3708` seconds, traveled location/entrance
coordinates, and unowned native local/runtime bytes whose meanings remain
unresolved. Events, all seven character records, gear, techs, inventory, names,
roster/joined and gold stayed exact; no owned repair was observed. Native saves
rewrote meta/common and `save_03.bin`; manual slot 1 stayed exact. This is scoped
continuation evidence, not a matched native Steam/DS pair or global-state proof.

Cleanup retained all test state outside the game folder. The complete restored
prefix user tree matches all 27 pre-test files, types, modes and symlinks; both
backup archives hash identically. Only original `steam_autocloud.vdf` remains,
app userdata is absent, game/input daemon stopped and Steam PID 98468 unchanged.
Screenshots confirm Steam OFFLINE and Cloud ON throughout; online sync was not tested.

T0 exits 0: ruff, basedpyright, xenon; private pytest **4,254 passed, 5 skipped**,
absent-private **2,947 passed, 1,312 skipped**, both **100% line/branch coverage**.
Release check **1,040/1,040**, `passed`/`complete` true, no frozen-case changes.
Unverified: Steam → DS, sidecars, matched T1, native field saves, battles,
late/NG+/vehicle continuations, general item/name effects, unknown runtime fields
and import/Cloud semantics. These remain required before M38 closes.

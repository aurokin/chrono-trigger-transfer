# Steam M39C — Heckran pre-boss checkpoint

October 27, 2026. **Partial: the natural run now has a qualified Heckran field
save; the boss and later campaign remain open.** [JSON](../../data/steam_m39c_validation.json)
records the source, hashes, comparisons and exact resume route. Two entries append
to the [corpus](../../data/steam_corpus.json), preserving all 23 earlier entries.
Private evidence is in main-checkout
`local-data/runtime-probe/pending-20261025/steam-m39c/`, mirrored on herb under
`~/workspace/ct-m37/m39c-20261027/`.

**Qualified native saves:** the exact M39B Medina manual save continued through
four encounters and a navigation loop to another Medina world `4E` save:
C/M/L levels 11/11/10, 2,252 G, 11:18. After its fresh manual load, four bugs,
four slimes, three bats and three Octoblobs plus a vase were defeated without an
observed knockout. Native Aura healing and one Shelter produced the pre-boss
field `4E` save: map `31`, (22,37), C/M/L levels 12/12/11, full HP 217/186/192
and MP 30/34/32, 2,907 G, 11:42. Both manual saves loaded in new Steam game
processes with field/menu inspection; this is displayed-state qualification,
not whole-payload RAM parity. No bookmark, Resume, save edit or converted input
was used in this run.

**Comparisons:** 3,244 enumerated semantic comparisons yield **2,915 matched,
274 player variance, 55 unknown**. All residuals remain enumerated. Native Magus
initialization uses the earlier executable-backed classification. The world
loop pair is mixed world/DS field; the pre-boss pair has the same counter,
party, save kind and map but independent native histories. Existing DS
provenance was used without new DS runtime loads. Opaque bytes, unowned locals
and global/container semantics remain unassessed. Both experimental directions
refuse both `4E` points under the existing early/`5D`/`6C` gate; no source or gate
changed and no converter defect is established.

**Navigation finding:** map `30` is the entrance, not the boss chamber. The main
river route uses exit (16,62), not the Magic Scarf side-room exit (29,62), then
passage `2F` (57,49) → (37,46) → (16,55) → sealed-box exit (16,33). River `31`
(5,48) leads down the western staircase into water. Follow the current south,
east and north, then ascend at x≈26, y≈48. The save point is left of the final
stairs; approach (22.5,37.996) from below/right. Read-only process positions and
map-specific party-to-actor bindings helped route ordinary keyboard input.
Initial map/actor assumptions, current drift, menu timing errors, unintended
item use, premature battle-end interpretations and failed save attempts are
retained. The failed `heckran4e-pre` snapshot still contains the earlier world
manual file and is excluded.

**Resume:** `snapshots/heckran4e-pre-qualified.tar.gz`, manual `save_00.bin`
SHA-256 `c139631ff3f41a04da93036a4adaed7327e066c224ff13a861bc2aed985a2dd2`.
After a fresh full-prefix backup, restore this folder and choose **Load Game,
manual slot 1, Yes**. Exit (24,36) reaches passage `2F` (52,33); north toward
(52,29) triggers Heckran. The JSON has the full operator steps.

**Checkpoint status:** runtime continues. The pre-test archive matches
`5378581e…ef7ff2f`; Steam remains OFFLINE, Cloud ON, without client restart or
display/KDE/CRT changes. Final restoration and local copying remain mandatory
before the session ends. T0 exits are all zero: ruff, basedpyright, xenon; private pytest 4,317 passed/5 skipped; absent-private 3,010 passed/1,312 skipped. Both reach 100% line/branch coverage. No conversion code changed; release check not rerun.
Unverified: Heckran victory, `5D`/`6C`, Epoch/V1/V2, both requested converted
native outputs, new DS reloads, NG+, opaque/global parity, online sync and haste.

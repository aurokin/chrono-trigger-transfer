# Steam M39C — native Zombor checkpoint

October 27, 2026. **Partial: five native checkpoints qualify through Zombor `5A`;
`5D`/`6C` and converted-output play remain open.** [JSON](../../data/steam_m39c_validation.json)
records hashes, residuals and resume instructions. Five entries append to the
[corpus](../../data/steam_corpus.json), preserving all 23 earlier entries. Private
evidence: main-checkout `local-data/runtime-probe/pending-20261025/steam-m39c/`,
mirrored on herb at `~/workspace/ct-m37/m39c-20261027/`.

**Qualified native saves:** the exact M39B Medina manual source continued to a
cave-loop world `4E` save (C/M/L11/11/10, 2,252 G,11:18), then the pre-Heckran
field `4E` save (map31,(22,37),12/12/11,full HP/MP,2,907 G,11:42). Heckran fell
on the first attempt without an observed KO; the vortex world `51` save loads
at (44,49),HP197/118/89,MP6/20/22,4,407 G,12:07. The native fair/End of Time/
Truce Canyon route, kitchen supplies and captain's Golden Helm yielded world
`57` at1F1(31,56),12/12/11,HP217/72/192,MP30/34/32,4,561 G,12:45. After a
Shelter, two Ozzie fights, five Potions and Zombor, world `5A` loads at
1F1(31,65),12/12/12,HP1/5/1,MP12/0/14,6,361 G,13:30. Zombor was won on the
first attempt with Crono/Lucca KO and Marle surviving5HP; native field restoration
sets KO members to1HP. Two Mid-Potions, magic, healing and automatic physical
attacks were used across the bridge fights. Menu/target mistakes and ineffective
attacks remain retained. All five manual saves loaded in new game processes with
field/menu inspection. No bookmark, Resume, converted source, save edit or memory
write was used. This qualifies displayed state, not whole-payload RAM parity.

**Comparisons:** 8,110 enumerated comparisons yield **7,321 matched,657 player
variance,132 unknown**; residuals remain enumerated. Magus initialization retains
the earlier executable-backed classification. The cave-loop pair mixes world and
DS field saves; other same-counter/party pairs still have independent histories.
Existing DS provenance was used without new DS runtime loads. Opaque bytes,
unowned locals and global/container semantics remain unassessed. Both directions
refuse all five points under the unchanged early/`5D`/`6C` gate. No converter defect
is established, and no conversion code changed.

**Route findings:** cave map30 is the entrance, not the boss chamber. Main river
exit(16,62) leads passage2F(57,49)→(37,46)→(16,55)→sealed-box exit(16,33), then
river31(5,48). Follow the western staircase into water, south/east/north against
the current, ascend near(26,48), then approach save point(22.5,37.996) from below/
right. The castle kitchen uses the lower east corridor, not the upper balcony.
Diagonal up-left crosses the staggered bridge corpses near(27,9). Read-only native
actor positions and map-specific character bindings guided ordinary inputs.
Failed routes/saves and timing errors remain evidence; stale `heckran4e-pre`
manual contents are excluded. Read-only boss HP candidates corroborated native
battle progression; the JSON records their offsets and limits.

**Resume:** restore `snapshots/zombor5a-world.tar.gz` after a fresh whole-prefix
backup, then **Load Game,manual slot1,Yes**. Manual SHA-256:
`a7c4b35822f77b44158bbe65d61f281af8d16ee93044bdc44d0acdf0ec2f4f12`.
Use a Shelter immediately, then continue toward Denadoro world(53,73), Tata and
`5D`; Lucca's Fire burns Ogan hammers. Attempt both admitted conversion directions.

**Checkpoint status:** runtime continues; final prefix restoration/copying remains
mandatory. The pre-test archive matches `5378581e…ef7ff2f`; Steam stays OFFLINE,
Cloud ON, without client restart or display changes. T0 exits are all zero: ruff, basedpyright, xenon; private pytest4,317 passed/5
skipped; absent-private3,010 passed/1,312 skipped;100% line/branch coverage. Unverified: `5D`/`6C`,Epoch/V1/V2, both
converted native outputs, new DS loads, NG+, opaque/global parity, online sync and
haste. No release check is required for these evidence-only changes.

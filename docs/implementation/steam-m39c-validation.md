# Steam M39C — native Tata 5D and both conversion directions

October 27, 2026. **Partial campaign coverage through Tata `5D`; two converted
outputs played natively.** [JSON](../../data/steam_m39c_validation.json) records
hashes, residuals, runtime limits and resume instructions. Six entries append to
the [corpus](../../data/steam_corpus.json), preserving all 23 pre-M39C entries.
Private evidence: main-checkout `local-data/runtime-probe/pending-20261025/steam-m39c/`,
with Steam originals retained at herb `~/workspace/ct-m37/m39c-20261027/`.

**Native continuation:** the exact M39B Medina manual save continued through a
cave-loop world `4E`, pre-Heckran field `4E`, Heckran victory world `51`, Zenan
pre-fight world `57`, Zombor victory world `5A`, and Tata world `5D`. Each manual
save loaded in a fresh game process with field/menu inspection. Heckran fell on
the first attempt without an observed KO. Zombor fell on the first attempt with
Crono/Lucca KO and Marle surviving at 5 HP; native field restoration sets KO
members to 1 HP. After a Shelter, the Tata Goblin/Ogan fight used Lucca's Fire to
burn the hammer, then physical attacks; the return encounter also completed.
The final natural save is world `1F1`(53,73), C/M/L12/13/12, HP50/126/147,
MP30/34/32, 6,881 G, 13:50. No converted source, Resume/bookmark, save edit or
memory write entered this natural chain. Failed routes, stale manual freezes,
target/menu mistakes and automatic battle inputs remain retained.

**Comparisons:** 9,732 enumerated fields yield **8,818 matched, 756 player
variance, 158 unknown**. Residuals remain enumerated; Magus initialization keeps
its earlier executable-backed classification. The cave-loop pair mixes world
and DS field saves; all pairs have independent native histories. Existing DS
reference provenance was used without new loads of those six reference files.
Ten experimental directions refused under the existing gate; both `5D`
directions produced plans. No converter defect is established; no code changed.
Same-point Steam→DS→Steam is byte-exact across the logical payload. DS→Steam→DS
changes 74 name-width bytes and two checksum bytes, with all eight normalized
names equivalent and no unclassified differences. Container/global/history
extension is not established by these round trips.

**Converted play:** DS→Steam loaded the converted manual slot in a fresh process,
won an entrance encounter, crossed the already-completed Tata trigger without
repeating the scene, saved natively and loaded that save in another fresh process.
Steam→DS loaded in a new harness session, crossed the Tata route without repeating
the scene, won the entrance encounter and returned to the world map. The initial
DS RAM comparison reported exactly the eight predeclared character-region bytes
cleared on native loading; all other captured regions matched. The DS native save advanced count29→30; its fresh reload retained exactly those
eight clears, with all ten other mapped regions exact. These are bounded route checks,
not proof of the remaining campaign or arbitrary story histories.

**Resume and cleanup:** restore `snapshots/tata5d-world-final.tar.gz` only after a
fresh whole-prefix backup, then **Load Game → manual slot1 → Yes**. Manual SHA-256:
`d2173ef23ff55741b81e236d8ea2afc7fa34cac38111e401f6eba9c859a5912b`.
Heal before continuing up Denadoro toward Masamune and the later `6C` gate.
Herb's game/input daemon are closed; the complete prefix-user tree is restored,
with archive SHA-256 exactly matching `5378581e…ef7ff2f` and all 27 regular files
matching. Steam's original process remains OFFLINE, Cloud ON. All test saves
moved into evidence; the local archive verified all 606 manifest files. DS harness
shutdown and final T0 results are recorded in the JSON.

**Limits:** `6C`, Epoch/V1/V2, later campaign, NG+, opaque/local/global parity,
online synchronization and haste remain unverified. This closes the bounded
M39C evidence run, not the Steam milestone or release decision.

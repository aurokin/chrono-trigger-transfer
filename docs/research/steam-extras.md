# Steam DS-era extras and vehicles

October 27, 2026. **Research only; no conversion code or support gate changed.**
[Derived evidence, reproduction and native control questions](../../data/steam_extras.json)
cover the pinned executable/resources, 44 Steam archives and 82 DS corpus slots.
Private tools/assets stay in main-checkout
`local-data/runtime-probe/pending-20261025/swarm-extras/`.
Steam offsets below add **δ = parsed name-table end − `B0F`**; DS offsets are slot-relative.

**Vehicles: storage and sampled consumers established; converted acceptance unverified.**
Steam `1E1F` is the one-byte selector corresponding to DS `205E`; `1E20/1E22`
are Epoch X/Y (`2060/2062`), and `1E24` its flags (`2064`). The JSON maps all
13 fields through serializer `59C5C5`, snapshot copy `612A00`, and core/world
copies `672BC0` / `672F70`. Steam dispatch `67D466` uses states 0 walking,
2 Epoch, 3 Dactyl, 4 boarding, 5 disembarking. Boarding writes selector 2 at
`67DBBA`; presence tests bit `80` at `67D692`, aboard sets `40` at `68E488`,
and the flight predicate requires state 2 and wings `20` at `695C70/695C79`.
This boarding path masks the current map with `1FF`; do not extrapolate DS's
documented `3FF` consumer to extra maps.

Enable explicit field ownership after native qualification: copy the serialized
selector directly; carry coordinates/location when the vehicle is present;
preserve DS padding and absent-vehicle coordinates. Keep transitions 4/5 and
unqualified pending flags gated. Do not infer aboard `40` from state 2: three
archives retain state 2 with flags `A0` and dock location `1D9`; another has
`A3`. Required herb controls: grant, boarding, wings/flight/landing, era parking,
End of Time docking, Dactyls, then both converted directions onto early templates,
movement, native save and fresh reload. Later-counter/local/item gates remain separate.

**Arena: sidecar, with a confirmed shared-byte guard misclassification.**
DS monster/progress lives at `217C..21E7`, `21EC..21EF`; training start/end
are u32 seconds at `21E0/21E4`, with the ordinary timer mirror at `21E8`.
Its owned script bytes are `2134..2136`, `2137&0C`. No Steam monster-record
counterpart is established: serializer `59D696..59D7A4` writes 80 extended bytes
then exactly 20 unrelated tail bytes and finishes, as all 44 archives confirm.
Arena script `29B` and wireless text assets remain; retention proves no playable
feature or persistence. Preserve DS Arena in a bound played-return sidecar,
shifting nonzero training timestamps by the restored timer's elapsed difference
to freeze training during Steam play. Refuse an active Arena location until qualified.
Herb/DS control: export a mid-training monster, play/save on Steam, return and
verify the monster, records and remaining duration after fresh reload.

Crucially, shared Blackbird confiscation is **`2137&80` ↔ `1E74&80`**:
Steam script `10D@181` sets it and `113@B53` clears it. The native DS `CF`
cell save has only `80`, but isolated `_coupled_gate` reports “DS Arena script
state is not owned.” Split mask ownership and the guard together; never clear
or exclude the whole byte as Arena. This does not bypass the other CF refusals.

**Sanctum/Vortex: shared progress candidates, copied exactly rather than ORed.**
Extended index `i` maps DS `2129+i` to Steam `1E66+i`. Sanctum script clusters
use `10..1F`, `30..31` (539 paired direct accesses); Vortex uses `20..24`,
`28..2F` (439). Feature grouping is inferred from message resources/script
clusters; direct operands, comparison operators and indices match in all examined
complete spans. Across the target families, **1,090 accesses pair without an
operand mismatch**, including Arena/shared latches. This is not whole-script
equivalence: 23 DS/27 Steam spans remain undecoded globally and nine recognized
extra-script branch targets per port remain unresolved. Leave `25..27` unknown.
Herb controls must cover both Sanctum eras, reversible puzzles, each Vortex's
terminal reward, and conversion onto different-progress templates. DS-added
chest masks `21..2B` and item IDs need separate proof before relaxing their gates.

**Extra ending: distinguish route state from endings history and NG+.**
Vortex terminal scripts `285/286/287` set extended `22` bits `01/04/02`;
each assigns stage `0A=1` only when the completion byte equals `07`.
Gaspar's `11B` script assigns 2; `24F` assigns 3 and 4. Thus stage DS `2133`
↔ Steam `1E70`, and completion DS `214B` ↔ Steam `1E88`, have matching
direct consumers. Player-visible stage labels still need native controls.
Carry qualified route progress; sidecar DS endings-seen `20F6..20F8`, whose
125-byte surrounding history band has no established Steam slot equivalent.
Do not derive title unlock, clear count or NG+ from stage 4. Collect native
three-Vortex, Gaspar, Dream Devourer/ending/reward and new-cycle controls first.
Also, DS `2167` ↔ Steam `1EA4` has shared-map `02/80` setters in Nizbel II
and Ocean Palace scripts; its exact roles remain unknown, not solely dungeon progress.

T0 exits 0: ruff, types, complexity; private **4,352 passed / 5 skipped**,
absent-private **3,045 / 1,312**, both **100% line/branch coverage**. Release
check **1,040/1,040**, passed/complete true. No game, emulator or remote session
ran; native extras/vehicle acceptance, complete route semantics and global state remain unverified.

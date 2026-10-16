# Native Hero Medal controls

Updated October 11, 2026. The independent SNES and DS controls completed the
Hero Medal award, one ordinary world save, a fresh-process reload and an unsaved
Tata revisit without a second award. This closes the native `60 → 66` control
block. Actual converted producers and return orders remain open; this evidence
adds no converter write ownership.

The machine-readable record is
[`data/native_hero_medal_validation.json`](../../data/native_hero_medal_validation.json).
It binds the immutable source and endpoint files, producer and consumer results,
reload reviews and earlier root acceptance records. Raw saves, images, scripts
and logs remain ignored under `local-data/runtime-probe/native-denadoro-summit-20261008/`.

## Award and persistence

| Observation | SNES | DS |
|---|---|---|
| Source story / save count | `60` / 30 | `60` / 30 |
| First closed award observation | Frame 2008 | Frame 3844 |
| Hero Medal ordinary inventory ID | `B3`, zero → one | `301F`, zero → one |
| Raw 512-byte event delta | Only index `000`, `60 → 66` | Only index `000`, `60 → 66` |
| Normal world save | Count 30 → 31 | Count 30 → 31 |
| Selected checksum | 10210, valid | 450465, valid |
| Whole-file changed bytes | 22 | 38 |
| Fresh reload | Ten mapped regions exact, no exceptions | Eleven mapped regions pass the original eight-byte exception contract |

The closed award changes only the story counter and the Medal inventory entry.
The ordinary sword `50` / `0050` remains one. All seven character records,
equipment, learned techs, names, roster/joined state, keys and gold hold. The
first observations of counter `66` and Medal-one occur together; the static
counter-before-item ordering was not sampled as an intermediate runtime state.

Both actual world saves contain primary `1F1 (51,110,0)`, previous
`098 (41,46,0)` and arrival `098 (42,44,4)`. Independent rereads of the frozen
files confirm the sole raw event delta, the complete saved character buffers
and the 22/38 whole-file difference counts. Unselected slots and their original
checksum bytes remain unchanged, including unused slots with invalid checksums.
SNES selected checksum bytes `1FF0/1FF1` are outside the selected `0A00`-byte
slot and are accounted separately.

The SNES save also changes selected offsets `589:92 → 00`, `5AD:A4 → 17` and
`5AE:22 → 02`. The DS selected residuals are `D42:92 → 00`, `209F:87 → C7`
and `20E6:00 → 80`; its saved world mode `2050` changes `02 → 00`. These
ordinary native writes were retained and reviewed with unknown current cause.
They do not establish new masks or ownership. DS `D58:22 → 02` is a serialized
music-request observation; currently playing audio was not verified.

## Reload and no-repeat consumers

The DS raw CLI reload comparison fails and remains preserved. Its separate
source-specific review admits exactly eight prospectively declared opaque
character cleanup triples, listed in the machine-readable record. Every other
mapped byte, all 180 key bytes and their inventory alias match. No generic
character mask, extra exception or reload retry was introduced. The SNES fresh
reload is exact across all ten mapped regions.

The native controls have different earned player states. Active HP/MP remain
SNES C259/26, M44/24, L250/12 and DS C247/18, M214/20, L144/2. SNES Marle's
44 HP is alive noncombat evidence; it does not relax a battle guard.

Each fresh loader revisits Tata, displays the postaward reply and returns to
standing world `1F1 (51,110,0)` with counter `66`, one Medal and one sword.
The full persistent buffers hold through these unsaved consumers. Ordinary
travel changes the previous-house X from frozen 41 to native 42; that value is
carried without repair. No second Medal or new save occurs.

Black and dim transition images are excluded from standing proof. Both final
SNES world images lack the HP/MP HUD. The DS first final world image has the
HUD; its second does not. Resource acceptance comes from complete byte checks.
The original inaccurate DS "both HUD" wording is preserved with a separate
image qualification, rather than silently rewritten. Earlier navigation
refusals, no-motion probes, producer extension and audit failures remain bound
to their original artifacts.

## File-only integrity review

The October 11 recheck covered 2,630 reference contracts across 2,597 paths.
All source saves, frozen endpoints, captures, images, result records and final
stopped ledgers retain their identities. Two earlier SNES log contracts are
explicitly historical: runtime output grew from 4,013 to 4,229 bytes, with the
original prefix exact, and stdout grew from zero to 4,096 bytes. The stopped
result already records both changes; its 533-entry final ledger binds the
current logs. Those earlier paused-ledger hashes remain unchanged, rather than
being relabeled as current equality. No generic mutable-path exception is added.

The DS endpoint and stopped-consumer ledgers independently rehash at 1,094 and
664 entries. The SNES endpoint, world-return and stopped ledgers contain 624,
525 and 533 entries. The machine record now binds these ledgers and the final
cleanup records with byte lengths. This is an integrity check of existing
native observations, not new gameplay. The SNES startup audio-driver error is
retained; audio acceptance remains open.

## Remaining acceptance

The implemented lineage-bound Medal return planner still needs actual converted
gameplay validation of the coupled counter, inventory and location writes,
ancestor/template identity and refusal boundaries. Both actual converted producer
families, game-written return orders, immediate save/fresh reload and receiving
no-repeat consumers remain
unverified. Bent Hilt progression, audio, exact-input replay and whole-campaign
acceptance are outside this native control block.

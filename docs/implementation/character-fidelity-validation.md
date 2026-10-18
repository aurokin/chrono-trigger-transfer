# Character Fidelity Validation — 2026-09-21

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

The initial mapping findings below date to September 21. The behavior section
includes the completed September 29 early-party and permanent-strength blocks.
These are selected scenarios within the eleven character behavior families, which
M9 later closed on ROM parity and T1 ([character parity](character-parity-validation.md)).

Controlled DS battles and ROM code analysis resolve the earlier EXP and HP
ambiguities and identify state needed for later character growth. This note
supersedes the preserved-EXP and HP-mirror interpretations in the
[initial runtime experiment](runtime-mapping-corrections.md). That earlier
experiment remains useful failure evidence.

Evidence records:

- [Controlled character progression](../../data/character_progression_validation.json):
  save/screenshot/RAM hashes and battle observations.
- [DS runtime and static evidence](../../data/character_runtime_static_evidence.json):
  US ROM and decompressed ARM9 hashes, instruction addresses, widths, and limits.

ROMs, saves, screenshots, and disassembly payloads remain ignored under
`local-data/`. The runtime sequence used ordinary cartridge loading and controller
input with read-only RAM capture, without cheats or RAM writes.

## EXP and level-up

Crono's displayed total EXP changed `42 → 57 → 72` across two battles. Remaining
EXP changed `18 → 3 → 58`; the second battle raised level `2 → 3`, maximum HP
`83 → 96`, and maximum MP `10 → 12`.

DS character `+0x1C` is total EXP, u32le. ARM9 `0202BE6C..0202BE80` reads and
writes a word and clamps it to `9,999,999`. Character `+0x3A` is remaining EXP
to next level, u16le: `0202BEE8..0202BF40` subtracts awarded EXP, increments
level, and reloads the next threshold when the countdown is exhausted.
The corresponding SNES fields are `+0x13` u24le and `+0x2B` u16le.

Transfer total EXP, remaining distance, and level together. The earlier
same-level corpus analysis actually grouped by MP and cannot justify keeping
EXP unmapped. A successful level-up on the baseline fixture does not by itself
prove a converted character's complete future growth path.

## Base, effective, and current HP

| Meaning | SNES character offset | DS character offset | Width |
|---|---|---|---|
| Current HP | `+0x03` | `+0x0A` | u16le |
| Base maximum HP | `+0x05` | `+0x10` | u16le |
| Effective maximum HP | `+0x3F` | `+0x08` | u16le |

DS `+0x10` is **base maximum HP**, not a mirror. Level-up code at
`0202BF8C..0202BFAC` grows and caps it. Equipment calculation uses that base
and applies the Silver/Gold Earring bonus (`300C`/`300D`, +25%/+50%, cap 999);
the result is committed to effective maximum `+0x08`. Current HP's setter clamps
`+0x0A` against the effective maximum.

SNES independently has the same distinction: `C2:8E82` heals current `+0x03`
against effective maximum `+0x3F`; `C2:8D1C` computes an earring-adjusted full
restore from base `+0x05`. Relevant instruction bytes were checked against the
local US ROM. Copying one value into both base and effective maximum loses
accessory semantics.

The recorded DS Silver Earring probe changed effective HP `96 → 120`, but its
bag item was inserted into a copy of a normal save before ordinary menu input.
That prepared fixture supports the field interpretation; it does not establish
natural acquisition or converted accessory behavior. The
[character behavior matrix](../../data/character_behavior_matrix.json) separates
that evidence from the native and converted experiments still required.

## Stats that survive recomputation

The six level-growth baselines are separate from currently displayed base and
equipment-adjusted stats:

| Baseline | SNES offset | DS offset |
|---|---|---|
| Power | `+0x2F` | `+0x3E` |
| Stamina | `+0x30` | `+0x3F` |
| Accuracy | `+0x32` | `+0x40` |
| Evasion | `+0x33` | `+0x41` |
| Magic | `+0x34` | `+0x42` |
| Magic defense | `+0x35` | `+0x43` |

DS recomputation at `0202B9E8..0202BB28` adds those baselines to growth based
on `level - 1`, then updates the corresponding unequipped stats. Transferring
only displayed stats risks losing source boosts on later recomputation.

Current magic defense, attack, and defense are DS `+0x4A/+0x4B/+0x4C`, matching
SNES `+0x3C/+0x3D/+0x3E`. Base magic defense is DS `+0x18`, SNES `+0x11`.
These fields, the growth baselines, corrected HP/MP, level, EXP/remaining EXP,
and supported equipment are now part of the implemented character planners in
both directions. Reverse conversion preserves an entire destination character
when source equipment or EXP is unrepresentable, rather than mixing incompatible
parts silently. Final automated/runtime checks remain separate from this
mapping evidence.

## Inventory correction

SNES bag quantities already exclude equipped items. The equipment routine at
`C2:9CC1..C2:9CD9` adds removed equipment to the bag and removes newly equipped
items. The save table at `FF:FA7B` copies RAM inventory arrays `2400/2500` into
save offsets `000/100`. Subtracting equipment during conversion therefore
removes legitimate spare copies. The merge now transfers bag counts directly;
see the [inventory contract](inventory-merge-design.md).

## Learned techs, TP, and magic access

The newer static evidence manifest binds the full 37-byte learned-mask layout,
seven learned counts, total/remaining TP, and the per-character magic gate in
both games. It compares all 116 shared tech descriptors: the first eleven bytes
match, establishing shared IDs and participant/property records. This replaces
the earlier candidate-only TP and incomplete mask interpretation.

The [mapping matrix](../overview/mapping-matrix.md) records exact offsets. Single
techs use eight MSB-first bits per character; dual groups own `0xE0`, triple
groups own `0x80`, and magic access owns `0x7F`. Remaining bits stay from the
template. Total TP uses SNES u24 / DS u32; remaining TP is u16 in both.

Both default planners transfer counts, masks, magic access, and all seven
characters' TP together. They require confirmed valid source and target tech
state, consistent counts/single masks, in-range TP, and representable character
loadouts. An unsafe loadout preserves the entire tech unit because rock triple
techniques depend on equipment. Matching descriptor records do not prove every
DS-specific runtime behavior or a complete converted learning trajectory.

## What remains unproven or preserved

The `*.default` profiles preserve unknown character bits, joined/reserve party state,
key-item/event coupling, and story/era/location state; the campaign profiles (the
defaults since October 17, 2026) carry story, location, roster and keys. Separate experimental
checkpoint profiles have their own bounded ownership and acceptance records.
Active-party changes only reorder the same unique members; a different active
membership is reported as loss and left from the template. Equal story counters
do not prove checkpoint compatibility.

Evidence here covers the inspected US versions and bounded fixtures, not all
regions, all equipment effects, or a complete faithful gameplay round trip.
The later [converted gameplay experiment](converted-gameplay-validation.md)
tracks source checkpoints and converted-game observations separately.

## Behavior coverage and remaining experiments

The [behavior matrix](../../data/character_behavior_matrix.json) defines eleven
open families with prerequisites and measured acceptance. Its first block uses
ordinary early-party saves for later level growth, gear/bag accounting, single
learning and actual dual-tech use. Aura Whirl (`39`) is a concrete first-dual
candidate: its participant mask is `C0`, while its learned bit is `80` in the
first dual group. Those are different masks. The bounded
[caller audit](../../data/aura_whirl_learning_evidence.json) now traces the DS
post-battle path: single-tech learning precedes the current-participant combo
scan, and both learned counts must reach one. The learned bit prevents duplicate
notifications. One zero-HP path invalidates a participant identity; this does
not establish every death/revive path or actual dual-tech use.

The [native learning controls](../../data/early_party_learning_controls.json)
now include independent SNES and DS Crono learning Cyclone from one remaining
TP on ordinary Gato funding routes. Count `0 → 1`, mask `00 → 80`, the learning
message and both living participants were captured. Healed pre/post normal
saves each match ten regions after fresh reload; DS separately retains its
eight known character-byte differences. The two participants' decoded fields
and mapped equipment agree across native platforms at both saved boundaries.

[Ten file-only conversions](../../data/early_party_learning_transport_validation.json)
retain the coupled learned/TP state and all target event bytes. Bounded native
Cyclone uses on both platforms show the menu, action and two-MP deduction
through battle settlement; the SNES use branch has a naturally acquired Iron
Blade. Native Marle learns Aura and Aura Whirl in the same battle on both
platforms; the coupled single/dual state survives healed normal-save reloads.
Ordinary Aura Whirl selections spend Crono two MP and Marle one MP through
settlement. DS heals Crono `87 → 96`, with Marle already full; SNES heals Marle
`62 → 87`, with Crono already full. SNES then normally saves before healing:
fresh reload retains spent MP `10/15` and actual current HP `59/87`. DS healed
before its later checkpoint, so it has no unhealed spent-MP reload assertion.
The September 29 runtime block below adds converted learning and use for these
selected techniques. The later equipped SNES Aura branch
has different TP/gear/history from DS; the earlier full-record equality claim
applies only to the original paired Cyclone boundaries.

A [native equipment control](../../data/early_party_equipment_controls.json)
records buying one Iron Blade for 350G, equipping it and returning the Wood
Sword to the bag. The attack field changes `9 → 11`; equip changes no events or
gold. The preceding merchant dialogue separately changes trial event `55` from
`84 → 95`. That September 28 package has no isolated immediate equipment reload
or converted-use acceptance. Later healed learning checkpoints retain the
equipped Iron Blade and spare Wood Sword through fresh reload. Their four
SNES-to-DS file checks also preserve mapped gear, complete decoded participant fields, tech state and
bag counts without changing target events. DS independently purchases the mapped
Bronze Blade for 350G, equips it, and returns item `01` to the bag with the
same attack change. Its settled “Sorry” dialogue preserves existing `55=DD`;
the differing native dialogue choices are not an event-equivalence test.
Its later first-food-cap save also retains the equipped blade and spare item
through fresh reload. This is retention after ordinary funding and prizes,
not an isolated immediate equipment-action reload.

The [September 29 runtime block](early-party-runtime-validation.md) adds four
direct converted threshold routes, native standalone Aura and sword-exchange
controls, and actual game-written returns. Each direct post-learning save
matches its original platform's native control across complete decoded
Crono/Marle fields, mapped equipment and technique state. Actual Cyclone, Aura
and Aura Whirl actions have separate MP/effect evidence and unhealed
normal-save/reload checkpoints. Crono's sword `02 → 01 → 02` exchanges conserve
bag-plus-equipped quantities through separately saved reloads. The
[curated runtime evidence](../../data/early_party_runtime_validation.json)
retains source ancestry, incidental changes, capture limitations and independent
reviews. Broader learning trajectories, participant changes and equipment
effects are outside this selected block.

The [permanent strength block](character-boost-validation.md) now records one
ordinary Power Tab / Strength Capsule consumption on Crono in each native
game, boosted/unboosted siblings through levels 3/4, weapon recomputation,
both direct conversions and both actual game-written returns. All 32 normal
save/reload pairs pass their declared expectations; boosted native and converted
checkpoints retain baseline strength 6 and consumed-item absence. Matched
native stat comparisons establish this low-stat scenario; other items,
characters, accessories and caps are outside it.

Other naturally obtained stat items and earrings can extend retained-boost,
HP recomputation and unequip evidence. Silver/Gold Studs provide an explicit
rounding case: the inspected SNES helpers reduce Napalm's three MP to two or
one. The bounded [DS use audit](../../data/aura_whirl_use_evidence.json) traces
rounding up for half/quarter discounts and ordinary Aura Whirl deductions of
two MP from Crono and one from Marle. It also binds current-battle menu
membership and MP validation. The separate
[SNES use audit](../../data/aura_whirl_snes_use_evidence.json) binds the normal
menu, partner-readiness check, queued action and per-participant deductions. It
keeps the exact-MP validation branch explicit; it does not establish a general
status exception. Complete readiness/status handling and discounted
battle behavior remain unverified; the bounded native ordinary-cost action above
does not establish either.

Magic access, rock-tech prerequisites and the later characters were settled by
the M9 ROM parity check. The inspected magic-learning predicate marks
single techniques for Crono, Marle, Lucca and Frog; Robo, Ayla and Magus do not
have single descriptors with that gate bit. Rock menu prerequisites and battle
availability are separate consumers. Ayla's inspected SNES battle initialization
also selects a weapon tier from her level, making a level `23 → 24` transition a
specific future test; DS equivalence is not yet established.

M9 closed all eleven families on ROM parity and the T1 state check instead of
per-family native and converted play; see [character parity](character-parity-validation.md).

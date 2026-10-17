# Mapping Matrix

This is the detailed ownership reference. Start with [project status](project-status.md)
for progress and [conversion strategy](conversion-strategy.md) for architecture.
Implemented mapping is not a guarantee of faithful in-game transport. Offsets are slot-local; character-relative offsets use SNES
base `0x200 + i*0x50` and DS base `0x045C + i*0x60` for the seven playable characters.

SNES HP/MP/EXP offsets below agree with the
[SNES adapter](../../src/saveconv/games/chrono_trigger/adapters/snes.py) and
[SNES offset data](../../data/confirmed_snes_offsets.json). DS owned offsets agree
with the [DS adapter](../../src/saveconv/games/chrono_trigger/adapters/ds.py) and
[character planner](../../src/saveconv/games/chrono_trigger/planners/characters.py).

## Legend

- **Implemented** — mapped by current code and supported by repository evidence;
  this does not mean a transferred playthrough was independently game-verified
- **Provisional** — likely correct, but needs one or more fixture checks
- **Blocked** — insufficient mapping to ship safely

## SNES → DS field matrix

| Domain | SNES source | DS target | Status | Notes |
|---|---|---|---|---|
| Save count | `0x59C` (1 byte) | `0x0D48` (u32) | Implemented | Direct numeric widening |
| Gold | `0x5E0` (3 bytes) | `0x0D44` (u32) | Implemented | Clamp to DS-safe range if needed |
| Party slot 1 | `0x580` | `0x0D38` | Implemented | Active IDs `00..06`; inactive IDs `80..86` retain identity. Only template active positions are reordered; the story-crossing profiles write the whole roster on Robo's join (2b) and on the 3b arrive hop. |
| Party slot 2 | `0x581` | `0x0D39` | Implemented | Same verified roster ordering as slot 1 |
| Party slot 3 | `0x582` | `0x0D3A` | Implemented | Same verified roster ordering as slot 1 |
| Character names (7) | `0x5B0 + i*6` | `0x0C98 + i*16` | Implemented | Five SNES glyphs plus a terminator / ten Shift_JIS bytes; preserve individual unrepresentable template names with explicit loss |
| Epoch name | `0x5B0 + 7*6` | `0x0D08` | Implemented | Treat as separate name field on DS |
| Silver Points | `0x655` (u8) | `0x027A` (u8) | Default preservation; experimental transfer | Separate `silver_points_experimental` profiles own this byte only between reviewed early-fair world-save families, with complete player transfer and matching household state |
| Cat Food | `0x662` (u8) | `0x0287` (u8) | Default preservation; experimental transfer | Only the opt-in `household_experimental` profiles write it, together with events `53/5D/5E`, between recorded families |
| Character level | `+0x12` (u8) | `+0x19` (u8) | Implemented | No level-copy field; prior interpretation overwrote MP |
| Character current HP | `+0x03` (u16le) | `+0x0A` (u16le) | Implemented | Current HP only |
| Character base max HP | `+0x05` (u16le) | `+0x10` (u16le) | Implemented | Growth input before equipment bonuses |
| Character effective max HP | `+0x3F` (u16le) | `+0x08` (u16le) | Implemented | Includes equipment effects; caps current HP |
| Character base stats | 7 u8 at `+0x0B..+0x11` | 7 u8 at `+0x12..+0x18` | Implemented | Includes magic defense |
| Level-growth baselines | `+0x2F,+0x30,+0x32..+0x35` (u8) | `+0x3E..+0x43` (u8) | Implemented | Power, stamina, accuracy, evasion, magic, magic defense |
| Character current stats | 9 u8 at `+0x36..+0x3E` | 9 u8 at `+0x44..+0x4C` | Implemented | Includes magic defense, attack, defense |
| Character equipment | Helmet `+0x27`, armor `+0x28`, weapon `+0x29`, accessory `+0x2A` (u8) | Weapon `+0x32`, armor `+0x34`, helmet `+0x36`, accessory `+0x38` (u16le) | Implemented | Category-prefix crosswalk; source order differs from destination |
| Character experience | `+0x13` (u24le) | `+0x1C` (u32le) | Implemented | Runtime battle/level-up and ROM word access; shared cap 9,999,999 |
| EXP to next level | `+0x2B` (u16le) | `+0x3A` (u16le) | Implemented | Remaining countdown transferred with total EXP and level |
| Character current MP | `+0x07` (u16le) | `+0x0E` (u16le) | Implemented | Corrected from the old level-copy interpretation |
| Character max MP | `+0x09` (u16le) | `+0x0C` (u16le) | Implemented | Corrected from the old level interpretation |
| Weapons inventory | `0x000 + 0x100` flat arrays | `0x06FC`, 111 × 4B | Implemented | Identity crosswalk; template-aware merge implemented in the default migration profile |
| Armor inventory | same flat arrays | `0x08B8`, 50 × 4B | Implemented | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Helmet inventory | same flat arrays | `0x0980`, 39 × 4B | Implemented | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Accessories inventory | same flat arrays | `0x0A1C`, 59 × 4B | Implemented | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Consumable items | IDs `0xBD..0xCF` in flat arrays | `0x0B08`, 43 × 4B; shared IDs `0x4001..0x4013` | Implemented | Default merge; opt-in exact source ordinary counts |
| Key items | IDs `0xD0..0xE7` in flat arrays | `0x0BB4`, 45 × 4B; shared IDs `0x5001..0x5018` | Implemented preservation; experimental exception | Includes barter materials; Pendant `D6` maps to `5007`; target key bytes preserved, except the Bike Key (`D5`/`5006`) gain the story-crossing profiles carry |
| Play time | `0x5E3` (6 clock counters + overflow flag) | `0x0D4C` (u32le seconds) | Implemented | DS mirror at `0x21E8`; sub-second precision lost; SNES caps at `99:59:59` |
| Map ID | `0x5F3` (u16le) | `0x0428` (u16le) | Read mapping; target preserved; experimental exception | Experimental coordinates require the recorded matching map; story-crossing profiles copy all three location tuples inside their windows (only the primary is validated, as a window pair; the secondary and tertiary are copied unchecked); the 3b window moves the party from the End of Time save point `0x1D0` or the 1000 A.D. map `0x1F0` to `0x1F0` or the 600 A.D. map `0x1F1`, and from the 2300 A.D. map `0x1F2` at `0x3C` to the End of Time save point at `0x4C` (the arrive hop); a source and template on the End of Time save point write no location; arbitrary map/era transport is unsupported |
| World / era | unresolved | `0x204A` is an independent u8 candidate | Blocked | Era interpretation remains unconfirmed; adjacent `0x204B` is separate |
| X/Y position | `0x5F5` | `0x042A` packed `X | (Y << 8)` | Default preservation; experimental exception | Cathedral profiles write recorded `(25,35)`; rescue profiles write `(35,26)`; both require matching map `0x01F1` |
| Story counter / event flags | counter `0x603`; event buffer `0x603..0x802` | counter `0x228`; event buffer `0x228..0x427` | Default preservation; experimental exceptions | Cathedral/rescue own recorded checkpoint/pickup bits; separate cat/candy and Silver Points profiles own their narrow histories/resource byte; story-history profiles set admitted chest and Truce Inn bits on a sidecar-backed return; story-crossing profiles also move the counter (`0x33`/`0x34`/`0x37`/`0x3C`, `0x4E`/`0x51`/`0x57`/`0x5A`, or `0x4C`/`0x4D`) and the admitted story bits of the hop's band (Arris Dome, Proto Dome and the Lab 32 race; Melchior's hut, Heckran Cave entry and ambushes, vortex, Truce Canyon pillar, Jerky chain and Zenan Bridge; or Spekkio's flag `0x0E1&02`; on the arrive hop the Factory and End of Time arrival bits `0x058&05`, `0x05C&20`, `0x0A8&40`, `0x1D0&03`); no whole-buffer mapping |
| Learned counts | `0x0430`, 7 bytes | `0x0C68`, 7 bytes | Implemented | Counts 0..8 must agree with single masks |
| Single-tech masks | `0x0437`, 7 bytes | `0x0C6F`, 7 bytes | Implemented | Eight MSB-first learned bits per character |
| Dual-tech masks | `0x043E`, 15 bytes | `0x0C76`, 15 bytes | Implemented | Own upper three bits; preserve lower five |
| Triple-tech masks | `0x044D`, 15 bytes | `0x0C85`, 15 bytes | Implemented | Own upper bit; preserve lower seven |
| Magic access | `0x07E3`, 1 byte | `0x0408`, 1 byte | Implemented | Own low seven character bits; preserve bit 7. The tech unit transfers only when source and template grant the same low bits; otherwise the template's unit is kept and reported ([probe](../research/magic-access-default-risk.md)). One exception: a story-crossing return across Spekkio's grant (counter `0x4C` to `0x4D`) whose source holds exactly the grant to its active party moves the unit ([3a](#experimental-story-crossing)) |
| Total TP | character `+0x16` (u24le) | character `+0x20` (u32le) | Implemented | Shared range 0..9,999,999 |
| TP to next tech | character `+0x2D` (u16le) | character `+0x3C` (u16le) | Implemented | Remaining countdown |
| Extras (Dojo) tech list | none | `0x20BB`, 15 bytes | SNES → DS only, with tech transport | Owned by every DS profile with `characters` (not `safe_v1`) when it transfers techs: template OR the bits the game's rule derives from the owned masks and joined mask `0x0D41` (re-derived after Robo's join writes `F8`); never cleared ([research](../research/ds-only-state.md)) |

## Validation limits

The “Implemented” label describes code ownership and current mapping evidence.
It is separate from observing the converted values in a running game. The US DS game display exposed errors in the old status map; see
[character fidelity validation](../implementation/character-fidelity-validation.md).
The earlier [status analysis](../implementation/status-block-validation.md) is
superseded for those fields. Consult
[progress validation](../implementation/progress-validation.md), and
[runtime validation](../implementation/retroarch-runtime-validation.md) for the
scope of evidence. Parser agreement alone cannot validate field semantics.

The [early-party runtime block](../implementation/early-party-runtime-validation.md)
adds converted Cyclone/Aura/Aura Whirl learning and use, bounded sword exchanges,
native controls and actual game-written return trips. Its saved post-learning
Crono/Marle fields, mapped equipment and technique state match the corresponding
native controls. The broader character
behavior families and story ownership remain separately bounded.

The [permanent strength block](../implementation/character-boost-validation.md)
adds ordinary native Crono boost consumption, boosted/unboosted controls through
levels 3/4, weapon recomputation, both direct conversions and both actual
game-written returns. Its 32 normal-save/fresh-reload pairs cover both control
states and converted routes; boosted checkpoints retain the measured effect.
Other items, accessories, caps and characters remain open; no
new field or progression write ownership follows.

Default forward ordinary inventory merging retains items absent from the source;
the opt-in `source_inventory`, Cathedral, and rescue profiles use exact source ordinary
counts in both directions. Both directions retain template key items. Tech state transfers as one coupled unit
only with confirmed valid counts/masks/TP and representable character loadouts.
Opaque flag bits remain unchanged. Default active-party writes require the same unique
members in source and target; membership changes preserve the target with loss.
Inactive IDs `0x80..0x86` retain their native positions and low character identity.
Sparse target parties require matching native position metadata; unsupported
high-bit IDs remain unknown and prevent ordinary party writes.
Default story, location, and party availability still follow the template. Equal story
counters alone do not establish a matching checkpoint.

## Current default migration write set

The default migration profile (`chrono_trigger.ds.default`) now owns:

- target slot checksum
- target slot save count
- target slot money
- target slot character-name buffers
- target slot Epoch-name buffer
- target slot active-party positions, only reordering the same unique members and preserving inactive bytes
- target slot character status fields for level, EXP/next-level distance, HP/MP, growth baselines, base/current stats, and equipment
- target slot ordinary inventory arrays through template-aware merge; key items and each entry's opaque fourth byte remain preserved
- coupled learned-tech counts/masks, TP totals/countdowns, and magic access when all character loadouts are representable
- target slot timer + mirror

Operator-facing reports should summarize that owned surface through
`outcome_summary.transferred`. The lower-level `mapped_fields` array is still
useful for debugging exact planner output, but it is no longer the first
surface users should read.

Compatibility profile IDs (the manual forward command still defaults to `safe_v1`):

- `chrono_trigger.ds.safe_v1`: conservative compatibility/debug profile that owns only names, resources, and party
- `chrono_trigger.ds.safe_v2`: compatibility alias for the current default migration write surface

Default preservation boundaries:
- target slot current-map word (read mapping is confirmed; general travel/event coupling is unowned)
- target slot packed X/Y position (the checkpoint exceptions below do not enable arbitrary coordinates)

## Preserve-only set (default DS migration profiles)

The converter preserves these without attempting semantic edits:

- DS header bytes
- other DS slots
- DS-only feature state (Arena, Lost Sanctum, Dimensional Vortex)
- unrelated tech-mask bits and unknown character flags
- key items and party availability/reserve slots
- story/event flags outside the selected experimental ownership
- current-map word (read mapping confirmed; arbitrary travel/event transitions remain unsupported)
- candidate era byte (interpretation unconfirmed, not written)
- X/Y position (DS field confirmed on read, but not written)
- unknown tail bytes
- `.dsv` footer metadata except what must change to reflect new raw payload size/wrapping

Operator-facing reports should surface this through
`outcome_summary.preserved` and `outcome_summary.blocked`, then let diagnostics
drill into `preserved_target_features` and `blocked_field_groups` only when
needed.

## Source-exact ordinary inventory profiles

`chrono_trigger.ds.source_inventory` and `chrono_trigger.snes.source_inventory`
replace the ordinary bag with shared source counts, including removing items
absent from the source. Both slots need checksum-valid raw inventory evidence.
Unknown/dummy/DS-only IDs, duplicates, half-empty entries, wrong DS categories,
counts above 99, and nonzero DS ordinary fourth bytes reject output. Key bytes
stay at their target positions; genuine source-key differences remain reported.

The corrected crosswalk applies to every profile: SNES `BD..CF` are consumables,
while `D0..E7` map to DS keys `5001..5018`. This fixes barter-material category
placement and the old Pendant mismatch. See the
[inventory contract](../implementation/inventory-merge-design.md) and
[ROM evidence](../../data/inventory_transport_evidence.json).

## Experimental Cathedral checkpoint ownership

The opt-in `chrono_trigger.ds.cathedral_experimental` and
`chrono_trigger.snes.cathedral_experimental` profiles add the same narrow
transition to their respective character/resource surfaces, with the strict
source-exact ordinary inventory policy:

| State | SNES offset | DS offset | Written value |
|---|---|---|---|
| Recruitment counter | `0x603` | `0x228` | `0x15` |
| Organ passage | `0x702` | `0x327` | Recorded event `+0xFF` state, `0x00` or `0x10` |
| Two castle chest pickups | `0x607` bit `40`; `0x621` bit `08` | `0x22C` bit `40`; `0x246` bit `08` | Source Ether and Potion/Tonic chest state; preserve all other bits |
| Guardia Forest stat pickup | `0x7D6` bit `08` | `0x3FB` bit `08` | Source Power Tab/Strength Capsule availability follows bag and stats |
| Complete roster | `0x580..0x588` | `0xD38..0xD40` | `00 02 04 01 80 80 80 80 80` |
| Joined mask | `0x5AF` | `0xD41` | `0xE8` |
| X/Y | `0x5F5/0x5F6` | `0x42A/0x42B` | Decimal `(25,35)`; map stays `0x01F1` |

SNES sources must match the recorded pre-organ, post-organ or
`post_organ_return` family. DS sources must match the independent native
post-organ church save or corrected `post_organ_treasure_return`; older
pickup-inconsistent DS descendants are rejected. The corrected return passed
immediate save/fresh reload and reverse battle/save/reload. See
[reference provenance](../../data/checkpoint_reference_provenance.json). Destination must match the
original pre-Frog family; both slots must have valid checksums. Fingerprints
normalize validated ordinary inventory and documented player fields. SNES uses
an ordered key projection for hashing only; actual key positions remain
preserved in the output. DS key bytes and all fourth bytes stay bound.

Proven battle scratch and SNES menu/battle RNG `0x5AD` are excluded from the
fingerprint. Other event bits, location, roster, and opaque bytes stay bound;
the extra SNES family records a different secondary X rather than relaxing
secondary-location ownership.

All character, equipment, name, tech, gold, save-count, and ordinary inventory
writes must complete without loss or preservation. Template key preservation is explicit.
Failed guards create an error and prevent output. The
[checkpoint model](../../data/cathedral_checkpoint_model.json) defines exact
masks; [DS scene evidence](../../data/ds_cathedral_scene_evidence.json) binds the
counter, organ bit, and Frog roster service. Runtime scope is recorded in
[checkpoint validation](../implementation/cathedral-checkpoint-validation.md).
No arbitrary roster, chapter, map, or whole event-buffer transport is enabled.

The two castle pickup flags were added after an independent September 26
[treasure audit](../../data/rescue_treasure_evidence.json) found that the original
templates disagree. Their source state must accompany the bag to avoid duplicate
pickups or lost availability. Those corrected outputs passed DS chest
interactions and the game-written reverse leg. A subsequent audit identified
`event1D3&08` as the Guardia Forest Power Tab/Strength Capsule pickup; this third
source flag now transfers with the bag and stats. Its DS immediate save/fresh
reload and tested no-award interactions pass; the game-written reverse SNES leg also passed battle/save/fresh reload. The historical trajectory below predates these corrections.

Runtime acceptance passed for this recorded family: forward DS load, organ
opening, battle, normal save/reload, followed by reverse conversion of that
played save into the original pre-Frog SNES template. The returned game retained
the open passage, won a battle, saved, and reloaded in a fresh process. No manual
patches or savestates were used in this profile-driven trajectory. This validates
the narrow checkpoint path and does not widen the fingerprint or field boundary.

## Experimental rescue checkpoint ownership

The opt-in `chrono_trigger.ds.rescue_experimental` and
`chrono_trigger.snes.rescue_experimental` profiles accept only recorded
post-farewell, pre-Marle sources at counter `0x1C`, world map `0x01F1`, and
coordinates `(35,26)`, against the original pre-Frog target families. Counter
`0x1C` before farewell and counter `0x21` after Marle recovery are not admitted.

In addition to the three source pickup bits above, this checkpoint owns:

| State | Event-relative offset or field | Written state |
|---|---|---|
| Story counter | `+0x00` | `0x1C` |
| Frog farewell | `+0xA1`, mask `0x20` | Set; retained lower bits produce `0x23` |
| Hall encounter latch | `+0xF3`, mask `0x08` | Actual source bit; native DS and SNES references differ |
| East conveyor | `+0xFE`, mask `0x08` | Set |
| Cathedral puzzle | `+0xFF`, mask `0x16` | Set |
| Complete roster | Nine entries | `00 02 84 84 01 80 80 80 80` |
| Joined mask | Joined characters | `0xE8` |
| X/Y | Same map `0x01F1` | Decimal `(35,26)` |

Admission adds exact source references without broadening fingerprint masks or
relaxing complete character, equipment, names, tech, resources, and ordinary-bag
coupling. Key items, fair/trial history, secondary location tuples, and unrelated
bits remain target-owned. Unknown event/location/opaque differences reject;
there is no whole-buffer story copy. The
[checkpoint model](../../data/cathedral_checkpoint_model.json) records exact
references and masks; [rescue evidence](../implementation/rescue-progression-evidence.md)
explains the independently traced producers and consumers.

All 11 offline cases pass. Both converted directions have completed immediate
normal save/fresh reload before map transitions and castle reentry without
farewell replay, Marle recovery, ordinary battle, and normal save/fresh reload.
The reverse input is the actual forward output's game-written DS descendant,
not the independent DS control. Converted Cathedral revisits are tracked
separately in [rescue transport validation](../../data/rescue_transport_validation.json);
these observations do not admit arbitrary `0x1C` or post-Marle saves.

## Bounded cat/candy history

`chrono_trigger.ds.cat_candy_experimental` and
`chrono_trigger.snes.cat_candy_experimental` exchange only these same-stage bits:

| Meaning | SNES slot offset/mask | DS slot offset/mask |
|---|---|---|
| Both cat-history bits | `0x657 & 03` | `0x27C & 03` |
| Candy complaint and testimony-flow latch | `0x658 & 30` | `0x27D & 30` |

They require one of four exact reviewed post-Marle fingerprints: native and
normal game-written swapped-history variants on each platform. Both source and
target roles are bounded. Existing normalization is unchanged; no unknown byte,
location history, key, household state or other fair flag becomes variable.
The complete ordinary player-state plan must succeed, including source-exact
ordinary inventory, with no reported loss and a play-time write. Whole-second
conversion remains derived. Checkpoint advancement cannot be combined with
this capability. Story, availability and position stay with the template.

[Validation](../implementation/cat-candy-transport-validation.md) separates native
controls, direct converted continuations and the actual game-written round trip.
Both converted directions and the game-written SNES → DS → SNES route pass
return travel, trial, first parcel and repeat after reload. This is not general
fair-history transport.

## Bounded Silver Points

`chrono_trigger.ds.silver_points_experimental` and
`chrono_trigger.snes.silver_points_experimental` own SNES `0x655` / DS `0x027A`
only between reviewed early-fair world-save families. They require complete,
loss-free player-state transfer and retain trial choices, prize/household state,
Cat Food and population. Scene-cache and fingerprint guards reject unreviewed
states. Native cap/spend controls and both actual return orders are recorded in
[Silver Points validation](../implementation/silver-points-transport-validation.md).
Cat Food's separately observed native cap does not grant conversion ownership.

## Experimental household

`chrono_trigger.ds.household_experimental` and
`chrono_trigger.snes.household_experimental` add one `household` group to the
source-exact inventory profile. Source and template must both match one of six
recorded native early-fair world-save families
([model](../../data/household_transport_model.json)); their fingerprint clears
only these four bytes beyond the checkpoint normalization. It writes the source's
four fair household events together or not at all:

| Event | Meaning | SNES slot | DS slot |
|---|---|---|---|
| `53` | Extra cat count | `0x656` | `0x27B` |
| `5D` | Per-leader prize dolls; `80` won cat | `0x660` | `0x285` |
| `5E` | Per-leader clones | `0x661` | `0x286` |
| `5F` | Cat Food | `0x662` | `0x287` |

Any failed guard rejects the whole conversion: source count above 16, food
above 200, `5E&80`, or extra cats without `5D&80`; prize or clone bits for a
character absent from the template's joined mask; the won cat unless the template
has at least two joined characters; `7C&01`, `14F&01` or the Clone key in either
save; a template saved in fair map `05`, `1B2` or `1B7`; combination with
checkpoint, cat/candy or Silver Points ownership; and any incomplete, lossy or
failed player-state plan. Silver Points, trial choices, keys, story and location
stay with the template. The guards follow the
[static census](../../data/household_consumer_static_evidence.json); four
file-only cases in `data/household_transport_cases.json` pass the offline checker.
Converted households are accepted in play for protocols B and C, including
actual game-written returns: house displays, fair-entry updates against the
formula, a repeat 40-point prize at the food cap and 17 fresh reloads
([validation](../implementation/household-transport-validation.md)). Only the
immediate game-written saves remain admitted sources. First prizes, the Clone
exchange, population 16, a converted empty-bowl branch (observed natively only) and ending consumers remain
unverified.

## Experimental story history

`chrono_trigger.ds.story_history_experimental` and
`chrono_trigger.snes.story_history_experimental` (story transport stage 1a;
[plan](../research/story-stage1-plan.md),
[evidence](../../data/story_stage1_admission_evidence.json)) add one
`story_history` group to the source-exact inventory profile. They own only the
event bits that the [admission table](../../src/saveconv/data/story_admission_table.json)
(version 2) admits, and write them set-only, by OR:

| Admitted bits | Meaning | Event (SNES `0x603+i`, DS `0x228+i`) |
|---|---|---|
| Chests 9, 24 | Prison storage room, prison stairwells | `0x002&02`, `0x004&01` |
| Chests 28, 30 | Truce Canyon (Power Glove), Queen's chamber 600 | `0x004&10`, `0x004&40` |
| Chests 109, 110, 111 | Lab 16 West | `0x00E&20/40/80` |
| Chest 119 (change S1, stage 2b plan) | Lab 32 West Entrance | `0x00F&80` |
| Chest 208 | Arris Dome food locker | `0x01B&01` |
| Chest 235 | Queen's tower 600 | `0x01E&08` |
| Chest 246 | Guardia prison tower | `0x01F&40` |
| Truce Inn NPC flags | Script `0x151` dialogue branches | `0x144&04/08/10/20` |

The generic DS world-read predicate accepts exact `00` or `02` at `0x2050`,
with every other mode, latch and entrance-copy guard retained. This native
engine flag classification changes no ownership: world-to-world output keeps
the template's flag, existing field-to-world writes remain `00`, and savepoint
`02` remains rejected. See the [native read validation](../implementation/ds-world-mode-read-validation.md).

A first hop (no story sidecar) writes no story byte and requires a
story-equivalent pair: both world saves, equal roster, joined mask, keys and
primary tuple, no other event difference, and byte-equal pickup bytes
(`0x001..0x020`, `0x1D3`) and admitted `0x144` bits. A return writes
`template | (source & changed)` for each event byte whose admitted bits the source
set since the ancestor recorded by a story-history sidecar. It requires the
template to equal the recorded origin (settled-slot hash), the template to equal
the ancestor on every pickup byte and admitted flag, and no counter, roster,
joined mask, key, primary map or story-event change. Any non-admitted change
(inn tuple, fair bytes, `0x1D3`, other chests) or cleared admitted bit rejects
the whole conversion, as do combination with checkpoint, cat/candy, Silver
Points or household ownership and any incomplete or lossy player-state plan.
Location, inn, fair and every other event stay with the template. The stage 1a
gameplay gate passed in both directions ([validation](../implementation/story-history-validation.md)):
returned chests read as already open with no second pickup, and the Truce Inn
NPC continues its dialogue.

## Experimental story crossing

`chrono_trigger.ds.story_crossing_experimental` and
`chrono_trigger.snes.story_crossing_experimental` (story transport stages 2a
to 3b; plans [2a](../research/story-stage2-plan.md),
[2b](../research/story-stage2b-plan.md), [2c](../research/story-stage2c-plan.md)
[2d](../research/story-stage2d-plan.md), [3a](../research/story-stage3-plan.md),
[2e](../research/story-stage2e-plan.md) and [3b](../research/story-stage3b-plan.md),
evidence
[2a](../../data/story_stage2_admission_evidence.json),
[2b](../../data/story_stage2b_admission_evidence.json) with the
[recorded rosters](../../data/story_stage2b_native_rosters.json),
[2c](../../data/story_stage2c_admission_evidence.json),
[2d](../../data/story_stage2d_admission_evidence.json),
[3a](../../data/story_stage3_admission_evidence.json),
[2e](../../data/story_stage2e_admission_evidence.json) and
[3b](../../data/story_stage3b_admission_evidence.json) with the
[S0-0 boot](../../data/story_stage3b_s0.json)) are the story-history
profiles plus a `story_crossing` group. The Bike Key boundary (2a) is a bounded
experimental scenario; the 2c window passed its gameplay gate with one direction
of the Zenan-to-Zombor step unplayed ([validation](../implementation/story-crossing-2c-validation.md)),
and its extension to Medina (2d, counter `0x4E`) passed its gate
([validation](../implementation/story-crossing-2d-validation.md));
Robo's join (2b) passed its gate in both directions
([validation](../implementation/story-crossing-2b-validation.md)). They own story steps inside
one window, labelled 3b, and only on a sidecar-backed return whose ancestor,
source and template are saves of the window, each with its counter on that
counter's map: 2300 A.D. world saves (the 2300 A.D. band, formerly the 2b
window); saves on the End of Time save point at `0x4C` and `0x4D` (3a,
[validation](../implementation/story-crossing-3a-validation.md)) and world saves
from `0x4E` on (2d) (the later band, formerly the 2e window). A hop that falls
outside the window is refused. A hop that ends in 2300 A.D. may change only the
2300 A.D. band's story bits, a hop that starts at the End of Time only the later
band's; only the arrive hop from `0x3C` to `0x4C` crosses the gap between them
and sees both, plus the Factory and arrival bits. The return from the End of
Time save point to a 1000 A.D. world save, new in 2e, passed its gate
([validation](../implementation/story-crossing-2e-validation.md)); the arrive
hop, new in 3b, passed its gate
([validation](../implementation/story-crossing-3b-validation.md)).

The [Tata counter tail](../research/story-tata-counter-plan.md), table version 11,
adds only an exact sidecar-backed ancestor `5A` / source `5D` / original template
`5A` return. All three records must be world saves on `1F1`. Only event `000`
may change among non-excluded events; the tail suppresses global pickup/history
allowances and requires entire events `007` and `074` zero in every role and
the planned output. It carries ordinary player writes, all three source location
tuples and DS world copies under the existing guards. Unchanged `5D`, skipped or
combined progression, Gauntlet and chest 50 remain refused. Actual planned writes
are checked for `5D`, world validity and exact source tuples. [Both actual return
orders](../implementation/story-tata-transport-validation.md) pass the three
reachable receiving consumers. The original `086` predicate remains pending;
earlier window gates remain separately bounded.

The [separate summit return contract](../research/story-summit-return-contract.md)
is implemented only for exact sidecar-backed `5D/60/5D` roles. It owns events
`000:5D→60`, `074:00→03`, `0F3:00→20`, `1F3:00→10`, all three exact source
location tuples and the existing DS world-coordinate writes. All other
normalized events hold, `007` is entirely zero, and excluded events remain
target-owned. Stable roster/joined/keys, a source bag Sword `50` count one and
target count zero with none equipped, exact origin/fork guards, export direction
and both slot identities, and complete loss-free player transfer are required.
Actual resolved output coupling is checked. This separate dispatch leaves the
Tata tail and packaged window masks unchanged. Converted summit gameplay and
both actual return orders remain pending; native producer/consumer evidence
does not close that gate.

The [separate Hero Medal return contract](../research/story-hero-medal-return-contract.md)
is implemented for exact sidecar-backed `60/66/60` roles. It owns only event
`000:60→66`, the three recorded source location tuples and existing DS entrance
coupling. All other normalized events hold, `007` is entirely zero, and excluded
events and DS world modes remain target-owned. The source/output bag must have
one unequipped Medal `B3` (DS native `301F`), the original target none, and both
retain one unequipped Bent Sword `50`. Exact origin/export/slot/fork guards,
unchanged roster/joined/keys and complete loss-free player transfer are required.
Explicit write-unit completeness and overlaps, resolved output and source-exact
ordinary inventory are checked. Packaged window masks remain unchanged. Both
converted producers, actual return orders and receiving consumers remain open.

The 2300 A.D. band (labelled 2b before 3b) runs from the Bike Key boundary (2a) through
Robo's join: 2300 A.D. world saves (map `0x1F2`) at counter `0x33`, `0x34`,
`0x37` or `0x3C`:

| Owned field | SNES | DS | Rule |
|---|---|---|---|
| Story counter | event `0x000` (`0x603`) | event `0x000` (`0x228`) | Value from the source; `0x33`, `0x34`, `0x37`, `0x3C` only; never falls; `0x3C` only from an ancestor at `0x37` |
| Arris Dome bits | `0x0A4&01/20/40`, `0x0EC&01/20/40` | same events | `&01` bits set-only; console toggles `0x0A4&20/40` are values |
| Proto Dome and race | `0x148&0F`, `0x150&03` (who stayed: `01` Marle, `02` Lucca), `0x150&04/08` (battles), `0x154&0F` (race) | same events | Values, battles set-only; pinned per counter: `0x148` and the battles `0x150&0C` `00` below `0x3C` (`0x148` `0F` at it), `0x150&03` set exactly at `0x3C`, `0x154` `00` at `0x33`/`0x34`, `00` or `09` at `0x37` and `09` at `0x3C` |
| Roster | `0x580..0x588` | `0xD38..0xD40` | Join hop only (`0x37` to `0x3C`): copied from the source, which must hold a recorded layout (any active order; reserve `82 01` or `01 82` with Marle staying, `02 81` with Lucca staying); otherwise target-owned and equal to the ancestor's |
| Joined mask | `0x5AF` | `0xD41` | Join hop only: `F8`; `E8` before `0x3C` on every save |
| DS join bytes | none | `0xD5A`, `0x20AE` | Join hop only: template value OR `0x08` (Robo); DS tech registry re-derived with `F8` |
| Chests in the window | stage 1a `0x00E&E0`, `0x00F&80`, `0x01B&01` | same | As stage 1a |
| Bike Key | `D5` at the lowest bag index the ordinary plan leaves empty | `5006` in the next empty key entry from `0x0BB4`; a full or holed key list rejects | Gain of one only; other keys stay with the template and must equal the ancestor's |
| Location tuples | `0x5F3`, `0x5F8`, `0x5FD` | `0x428`, `0x42E`, `0x434` | All three copied from the source; only the primary is validated (`0x1F2`, template equal to the ancestor); secondary and tertiary (the last field, e.g. `0x0D6`) are unchecked |
| DS world copies | none | `0x2052..0x2055` | Primary X×8, Y×8 |

Outside Robo's join the roster and joined mask are never written and must
equal the ancestor's. A reserve or joined change between two `0x3C` saves (a
Proto Dome swap after a carried join) is refused; a join whose source swapped
before saving carries that recorded roster. The template's party must equal the
ancestor's on every hop. The join's only stripped loss is the exact
party-membership loss for Robo in and the stay-behind member out.
Template-owned on a join: DS `0xD6F`, `0x20AC` and the item registry, and SNES
`0x41..0x4E` of Robo's block (`FF` until his first SNES battle).
Template-owned and guarded: the DS-only script block `0x2129..0x2178` and
`0x43A`/`0x43B` (must hold the window value, `0x2138 = 06` in this band), event
`0x1E0` (pinned `00` with `0x0E1&02` below `0x4D`, equal on every save and in
the tech plan; a source and template that differ are named as `magic access
differs`), SNES `0x803..0x815`, music, battle cursor, DS locals, minimap and
registries. The Factory and End of Time bits, every story bit of the later band
and the Factory scene toggles `0x058&18`/`0x05C&0F` are pinned clear on every
save of this band. The Bike Key must be held exactly from counter `0x37`
on, and the Seed never, on the source, template and planned output. The only
player loss a crossing removes is the Bike Key loss its write replaces, plus
the membership loss on a join. The Bike Key gain is admitted only on a hop
that ends in this band. Route bans (a world save after entering the Factory, a
Proto Dome swap between two `0x3C` saves, meeting Johnny without racing or
winning the race, the Bike Key and the join in one conversion) are refused as
`not supported in the 3b window` with the fallback to an earlier world save or a default profile. The
stage 2a gameplay gate passed in both directions
([validation](../implementation/story-crossing-validation.md)), and so did the
2b gate ([validation](../implementation/story-crossing-2b-validation.md)).

The Medina-to-Zombor part of the later band (labelled 2d, then 2e, before the merges) is
the 2c window (Heckran to Zombor, across the era change) extended down to
Medina: counter `0x4E` and `0x51` on the 1000 A.D. map `0x1F0`, and `0x57` and
`0x5A` on the 600 A.D. map `0x1F1`. Reports of earlier versions named it 2c or
2d.

| Owned field | SNES | DS | Rule |
|---|---|---|---|
| Story counter | event `0x000` (`0x603`) | event `0x000` (`0x228`) | Value from the source; `0x4E`, `0x51`, `0x57`, `0x5A` only; never falls; the output's counter and the written primary map must form a window pair |
| 2c story bits | `0x0A6&01` (Truce Canyon pillar), `0x0A9&1E` (Jerky chain), `0x19A&01` (Gold Helm), `0x19A&06` (bridge battles) | same events | Set-only; pinned per counter on every save and the planned output (`0x4E` and `0x51`: all 0; `0x57`: `01`, `1E`, `01`; `0x5A`: `01`, `1E`, `07`) |
| 2d story bits | `0x19A&40` (Melchior's hut), `0x1A3&02` (Heckran Cave entered), `0x1AE&01/02/04/10/20/80` (ambushes), `0x1F0&01` (vortex taken) | same events | Set-only, this window only; `0x1F0&01` clear at `0x4E`; `0x1A3&02` and `0x1F0&01` set from `0x51` on; the unseen ambushes `0x1AE&08/40` stay nominated and are refused |
| Chests | stage 1a entries | same | As stage 1a; chest 31 (`0x004&80`) stays nominated and is refused |
| Location tuples | `0x5F3`, `0x5F8`, `0x5FD` | `0x428`, `0x42E`, `0x434` | All three copied from the source, map IDs included, so the era follows the source |
| DS world copies | none | `0x2052..0x2055` | Primary X×8, Y×8 on both eras |

No key moves in the later band; the keys must equal the ancestor's, and the
Seed and the Jerky are never held. Each band may change only its own story bits
(2300 A.D.: `0x000`, `0x0A4`, `0x0EC`, `0x148`, `0x150`, `0x154`; later:
`0x000`, `0x0A6`, `0x0A9`, `0x0E1`, `0x199`, `0x19A`, `0x19C`, `0x1A2`, `0x1A3`,
`0x1AE`, `0x1E0`, `0x1F0`, with `0x1E0` written only by the tech plan), so an
Arris Dome toggle on a later revisit of 2300 A.D. is refused; chest and Truce
Inn entries are shared. The DS-only block must hold `0x2138 = 07` from the End
of Time arrival on, and `0x2129 = 00` on world saves. Pinned on every world
save of the later band and the planned output: the Medina bits `0x199&80`,
`0x19C&20` and `0x1A2&01` set, the Bangor Dome gate bit `0x0A6&02` clear,
Spekkio's grant (Crono's `0x1E0&41` and `0x0E1&02`) set, and, from `0x4C` on,
the Factory bits (`0x058&05 = 05`, `0x05C&20`, `0x1D0&03`), Gaspar's first talk
`0x0A8&40`, the final Proto Dome and race bytes (`0x148 = 0F`,
`0x150&0F = 0C`, `0x154 = 09`) and clear Factory scene toggles; on a
world-to-world hop magic access never moves. Event `0x14C`,
the Proto Dome Portal touch counter, is template-owned (change S2) and never
compared. Template-owned across the era change: DS mode bytes, music (SNES
`0x5AE`, DS `0xD58`, DS world song `0x2082`), battle settings (SNES `0x589`, DS
`0xD42`), DS locals, minimap and area registry. Route bans (the Bangor Dome
gate, Medina entered without the pillar, a declined vortex, an unseen ambush,
the Proto Dome Power Tab, a magic-access difference, a skipped Gold Helm, an inn
rest, chest 31) are refused as `not supported in the 3b window` or `magic access
differs`, with the fallback to an earlier world save or a default profile. The
stage 2c gameplay gate passed for Legs A and C and every reachable control; a
DS-played Zenan-to-Zombor step (Leg B) is blocked at the Zombor battle and
unplayed. The `0x4E` extension passed its gate
([validation](../implementation/story-crossing-2d-validation.md)).

The End of Time part of the later band (labelled 3a, then 2e, before the merges) holds the
saves on the End of Time save point (map `0x1D0`, tile (24,22), any facing) at
counter `0x4C` (before Spekkio's grant) or `0x4D` (after it)
([plan](../research/story-stage3-plan.md#3-stage-3a-plan)). Its records take the
save-point test instead of the world-save test: `0x1CF = 80`, `0x1ED = 00`,
`0x197 = 00`, and on DS `0x204A = 2`, `0x2050 = 0` and `0x2129` `00` or `80`.
Its gameplay gate passed in both directions
([validation](../implementation/story-crossing-3a-validation.md)); the DS probe
P0 found no field byte changed by a native grant
([findings](../../data/story_stage3_ds_probe.json)). The rows below are the
hops whose source stands on the save point.

| Owned field | SNES | DS | Rule |
|---|---|---|---|
| Story counter | event `0x000` (`0x603`) | event `0x000` (`0x228`) | Value from the source; `0x4C`, `0x4D` only; never falls |
| Spekkio's flag | `0x0E1&02` | same event | Set-only, this window only; pinned `00` at `0x4C` and `02` at `0x4D` |
| Magic access and the tech unit | `0x07E3`, counts, single, dual and triple masks, total and next-tech TP | `0x0408`, the same fields, the DS tech registry | Only on a return across the grant (ancestor `0x4C`, source `0x4D`), by the tech plan under the override O1; the event delta never writes `0x1E0` |

O1 is keyed on the grant, not on the window, so a later window that spans it
reuses it. It applies only when the tech plan kept the template's unit for the
typed `magic_access` code, the ancestor and template hold no magic access, the
source's `0x1E0&7F` is exactly the grant to its active party (`0x40` with the
bits of Crono, Marle, Lucca and Frog among roster positions 0-2; Crono active,
Robo not), and every source tech byte and TP value equals the origin's except,
per granted member, count `c <= 2 -> 3`, single mask `|E0` and next-tech TP
`0xA0` (Marle `0x96`). It re-emits the unit from the source with only the
magic-access check off, refuses the hop if anything is still kept, and checks
each granted member's planned count and next-tech TP. Default profiles and
every other hop keep the preservation. Pinned on every End of Time save:
Gaspar's talk `0x0A8&40`, Proto Dome cleared (`0x150&0F = 0C`), the Medina
bits `0x199&80`, `0x19C&20` and `0x1A2&01` clear, and magic access per counter
(`0x1E0&7F = 00` at `0x4C`; `0x1E0&41 = 41` at `0x4D`), also on the planned
output, whose `0x1E0` is the tech plan's. On the planned output each of
Crono, Marle, Lucca and Frog has a tech count of 3 or more exactly when the
member's bit is set. Template-owned when the source and template stand on the save point:
the location tuples, every scene and field byte, DS mode bytes, world copies,
locals, `0x2138` (`07`), the DS music history `0x20B6` (which a native DS grant
sets bit `0x20` in; such an output keeps the template's), keys, roster and
joined mask. Route bans: Spekkio's grant or talk with Robo in the party
(`0x1E0&08`, `0x0E2&01`), a won Spekkio fight (`0x0E1&FC`) and a save away from
the save point other than the world saves of the hops below; each falls back to
an earlier save or a default profile.

The return from the End of Time save point to the world map is new in 2e
([plan](../research/story-stage2e-plan.md#3-the-minimal-2e-rule)) and passed its
gate ([validation](../implementation/story-crossing-2e-validation.md)): an ancestor and template on the save point at `0x4D` and a
source on the 1000 A.D. map at `0x4E` or `0x51`. The location follows the
source's kind, so this hop writes the source's location and clears the latch:

| Owned field | SNES | DS | Rule |
|---|---|---|---|
| Story counter and story bits | events as above | same events | Delta from the source; adds the Medina arrival bits `0x199&80`, `0x19C&20`, `0x1A2&01` (admission table version 9), and at `0x51` the cave and vortex bits |
| Location tuples | `0x5F3`, `0x5F8`, `0x5FD` | `0x428`, `0x42E`, `0x434` | All three copied from the source (the world tile and the Medina Portal map) |
| DS world copies | none | `0x2052..0x2055` | Primary X×8, Y×8 |
| Save-point latch | event `0x1CF` (`0x7D2`) | event `0x1CF` (`0x3F7`) | Written `00` by the location writer on this hop only, and only for the change `80` to `00`; the event delta never writes it |
| DS world mode bytes | none | `0x204A`, `0x2050`, `0x2129` | Written `5`, `0`, `00` |

Template-owned on this hop: DS locals (the save point's residue), the DS world
song `0x2082`, area registry, minimap, music history and bestiary, the field
song (SNES `0x5AE`, DS `0xD58`), the battle cursor, `0x14C`, magic access and
the tech unit, keys, roster and joined mask. L2 applies the plan's story and
location writes to the template and requires the world-save test to pass.
Refused as `not supported in the 3b window`: an ancestor at `0x4C` (Spekkio's
grant and leaving the End of Time in one conversion), a source at `0x57` or
`0x5A` (reaching 600 A.D. in the same conversion) and a save on the End of
Time save point at `0x4E` or later; the reverse, a 1000 A.D. or 600 A.D. world
source onto the save point, is a counter regression or no window pair.

The arrive hop is new in 3b
([plan](../research/story-stage3b-plan.md#2-design)): an ancestor and template on
the 2300 A.D. map at `0x3C` (after Robo's join) and a source on the End of Time
save point at `0x4C` (before the grant). It writes the source's location and
roster and sets the latch:

| Owned field | SNES | DS | Rule |
|---|---|---|---|
| Story counter and story bits | events as above | same events | Delta from the source: `0x000` `3C` to `4C`, `0x058&05` (Factory entered, Robo's console), `0x05C&20` (B1 hatch), `0x0A8&40` (Gaspar's first talk), `0x1D0&03` (password, Power Core), `0x150` to `0C`, admitted chests, and the Arris Dome console and rat-password bits `0x0A4&61`/`0x0EC&61` when the leg changed them on a 2300 A.D. revisit before the Factory (the 2300 A.D. band admits them; they are not pinned after the Factory, where `0x0A4&20` varies by route); admission table version 10 |
| Factory chests (change S3) | `0x010&2E` (121-123, 125), `0x011&0F` (128-131), `0x013&18` (147, 148) | same events | Set-only, this hop only; nominated in the table, so every other hop and stage 1a refuse them; 124, 126 and 127 (`0x010&D0`, set by no save) stay refused |
| Location tuples | `0x5F3`, `0x5F8`, `0x5FD` | `0x428`, `0x42E`, `0x434` | All three copied from the source (the save-point tile and Spekkio's room) |
| Roster | `0x580..0x588` | `0xD38..0xD40` | Copied from the source, which must hold a recorded End of Time layout (Crono, Marle and Lucca in any order, reserve `82 81 03`); the planned output too; joined stays `F8` |
| Save-point latch | event `0x1CF` (`0x7D2`) | event `0x1CF` (`0x3F7`) | Written `80` by the location writer on this hop only, and only for the change `00` to `80` |
| DS world copies | none | `0x2052..0x2055` | The save point's recorded world entry: the R-Series drop (54,24), written `432`, `192`; a DS source must hold the same |
| DS mode bytes | none | `0x204A`, `0x2050`, `0x2129` | Written `2`, `0`, `80` |
| DS script block | none | `0x2138` | Template value OR `0x01` (`06` to `07`) |

Template-owned on this hop: DS locals (rewritten by the game on load, step 0
S0-0), the DS world song `0x2082` and field song `0xD58`, the SNES song `0x5AE`,
minimap, music history `0x20B6`, bestiary, battle cursor memory, `0x14C`, keys,
the joined mask and magic access. The only stripped loss is the exact
membership loss for the member who stayed behind in Proto Dome in and Robo out.
L2' applies the plan's story, location and roster writes to the template and
requires the save-point test, the source's tuples and roster and, on DS, the
recorded copies and `0x2138 = 07`. Refused as `not supported in the 3b window`:
an ancestor other than `0x3C` (Robo's join and the End of Time in one
conversion), a source other than `0x4C` (the End of Time and Spekkio's grant in
one conversion), a world source across the End of Time, a source at the End of
Time at `0x48` to `0x4B`, a source inside the Factory (the B1 save point), and
the Crane Room console or a crane code (`0x058&60`); `0x42`/`0x45` world saves
are no window pair.

## Experimental campaign story

`chrono_trigger.ds.campaign_experimental` and `chrono_trigger.snes.campaign_experimental`
extend the source-inventory profiles with the `campaign_story` group
(`planners/campaign_story.py`). They cannot be combined with the story-history,
story-crossing, checkpoint, Silver Points or household groups.

| State | Owner | Rule |
|---|---|---|
| Event buffer (SNES `0x603`, DS `0x228`, 512 B) | source | Every byte except `0x14C`, `0x1EC`, `0x1EE` and the DS-only bits `0x021..0x02B`, `0x1FA&09`, `0x1FB` (template-owned; [evidence](../../data/ds_only_event_bits.json)). Magic access `0x1E0` travels with the tech unit, which follows the story here |
| Location tuples | source | All three tuples. World saves: DS world copies `0x2052..0x2055` = primary × 8, modes `0x204A/0x2050/0x2129` = `5/0/00`. Save-point field saves: copies = the area's entrance × 8 (`saveconv/data/ds_world_entrances.json`; template's when unknown), modes `3/2/80` (End of Time `2/0/80`) |
| Roster, joined mask | source | The party planner's reorder-only writes are replaced |
| Key items | source | DS key list rewritten in source order (flags byte 0); SNES bag rebuilt with ordinary items in ID order, then keys in source order |
| DS join bytes `0xD5A 0xD5B 0x20AE 0x20AC` | derived | Bit-reversed joined mask under `7F/03/1F/08`; `0xD5A` bit 2 always set and bit 7 from `D2`; unconfirmed `0x20AE`/`0x20AC` bits stay the template's |
| DS script block `0x212A..0x2178`, engine bytes `0x43A/0x43B` | derived | 0 through `A2`, except the era bytes; later sources keep the template's DS-only content state |
| DS era bytes `0x2138 0x2166` | derived | Per-bit bands from native and public DS saves (600 A.D. `12`, 2300 A.D. `33`, prehistory `7E`, 12,000 B.C. `9F`; `0x2166` also `A2`, `D2`, `D6`); template between a band's ends; other bits 0. `0x2138&01` = `0x0A8&40` |
| Save count | source, clamped | DS stops at 99; larger SNES counts clamp with a reported, sidecar-captured loss |
| DS tech registry | derived | Re-derived from the written joined mask and tech state |
| DS-only history, SNES `0x803..0x815`, opaque bytes | template | Unchanged |

Sources must be world saves or field saves made on a save point (`0x1CF&80`), at counters up to `D6`. A campaign world save must hold `0x1CF` and `0x1ED` at 0; the prison countdown `0x197` is route residue and travels with the events. Evidence: [campaign differential](../implementation/campaign-differential-validation.md).

## DS → SNES boundary

`ds-to-snes` has a real template writer using `chrono_trigger.snes.default`.
It transfers names, Epoch name, money, save count, party, time, and the
confirmed character subset above when representable. Unrepresentable equipment
or EXP preserves the entire destination character. Shared ordinary inventory
replaces destination shared items; key items and unknown IDs remain from the
SNES template. Learned techs, TP, and magic access use the same coupled guards
as forward conversion. Default story/location and party availability stay preserved;
the opt-in Cathedral and rescue profiles add only their guarded transitions above.
DS-only features are reported as losses. `ds-to-snes-report` exposes planning separately.
See [reverse representability](../implementation/reverse-representability.md).

## Further validation

Active-ID and inactive-roster mapping have corpus, independent code traces and
native departure/reload evidence. Broader membership ownership still requires a
checkpoint contract. Name and inventory mappings are implemented; new cases need
focused native evidence rather than repeating their original discovery plans.

The [roadmap](roadmap.md) orders current work. The
[character behavior matrix](../../data/character_behavior_matrix.json) lists
remaining behavior families. [Open questions](../implementation/open-questions-and-experiments.md)
track unresolved semantics; the [mismatch policy](../implementation/mismatch-policy.md)
defines exact, derived, preserved, lost, ambiguous and blocked outcomes.

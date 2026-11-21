# File Format — Chrono Trigger DS

This file is normative for the DS adapter.

## Canonical input

Use raw DS cart-save bytes internally.

Accept:
- raw `.sav`
- DeSmuME `.dsv`

Normalize `.dsv` to raw bytes immediately on read, and optionally re-wrap on write. DeSmuME documents `.dsv` as a raw save file with a footer, with game data beginning at offset `0x0000`. [SRC-13]

An independent converter script (`dsv2sav`) corroborates the same wrapper model:
`DSV` is raw save payload plus footer, and `DSV ⇔ SAV` is wrapper removal/addition
rather than semantic conversion. [SRC-18]

## DS-only content matters

Nintendo’s official DS page confirms the DS release adds:
- a new dungeon,
- DS Wireless Play,
- touch-screen functionality,
- classic mode. [SRC-01]

Community material around Arena of the Ages shows additional state that is not identical to ordinary field/map progress. [SRC-14] Chrono Compendium also notes the DS/Steam versions include a separate block of memory for new variables/event flags outside the original memory assignment space. [SRC-15]

**Therefore:** unknown DS bytes must be preserved unless explicitly mapped.

## Confirmed header / slot layout

The DS save editor source (`SaveData.cs`) is the most useful public source found. It confirms:

- a 30-byte Shift_JIS string check at absolute file offset `0x04`,
- expected text value: `フォーマット済みファイルデータ`,
- visible slot-local addressing rule
  `absolute = 0x28 + slot_index * 0x2800 + local_offset`. [SRC-07]

### Engineering interpretation

From that addressing rule, the visible adventure-slot region begins at absolute `0x28`.
Anything before `0x28` is **header / non-slot data** and should be preserved from the input/template save.

### Visible slot count

The DS editor UI exposes exactly:
- Slot 1
- Slot 2
- Slot 3 [SRC-10]

Treat the DS save as having **three visible adventure slots** for converter purposes.

## Separate settings record and title gate

The USA ROM also stores a file-level settings record at absolute `0x7828`, length
`0x7D8`, after the three adventure slots. Its checksum is the u32 byte sum of
record bytes `[4:0x7D8]`, stored at record `+0`; stored length is at `+0x24` and
u16 version `0x000B` at `+0x28`. Title startup reads this record separately. Nonzero
byte `+0x31` (absolute `0x7859`, native `01`) enables New Game+; `+0x34` is the
last-slot cursor. Adventure-slot `0xD54..0xD55` holds a separate u16 clear count.
The converter preserves the settings record by default. The clear count is restored from a bound sidecar and rises to at least 1 for an SNES New Game+ source ([mapping matrix](../overview/mapping-matrix.md#ds-only-history)).
`--unlock-new-game-plus` enables the `title_unlock` file write at `0x7859` (`00→01`)
with source completion proof. It requires the native settings type, length and
u16 version before writing, then recomputes only the settings checksum at `0x7828`.
An already nonzero gate keeps its bytes. The option does not change adventure clear counts. See
[title-gate evidence](../../data/ngplus_title_evidence.json) and
[the ownership rule](../implementation/ds-history-validation.md#title-new-game-availability-research-only).

Conversion requires the complete file through the end of the settings record
(`0x8000` bytes). The selected adventure record must carry the native Shift_JIS
type marker `クロノトリガーセーブデータダミー` at `+0x04..+0x23` and declare
length `0x2800` at `+0x24`. Empty or never-written source slots are refused.

## Confirmed per-slot checksum

`SaveData.cs` computes a checksum for the currently selected slot by:
- summing every byte from local offset `0x0004` through `0x27FF`,
- writing the 32-bit sum to local offset `0x0000`. [SRC-07]

### Normative checksum rule

For one DS slot:
- `checksum = sum(slot_bytes[0x0004:0x2800])`
- write that value as little-endian `u32` at local offset `0x0000`

Validate the selected target slot before patching and recompute only its
checksum. Empty non-target slots can have invalid checksums in a cartridge save
that loads normally. Preserve those slots byte-for-byte; do not reject a valid
selected slot or repair its neighbors merely because their checksums differ.
See [runtime mapping corrections](../implementation/runtime-mapping-corrections.md).

## Serialized state and bounded meanings

The US ROM's paired serializer and loader establish the following structural
bindings. The [metadata audit](../../data/post_marle_metadata_bindings.json)
records the exact instruction spans and hashes, including all fifteen changed
bytes from the [post-Marle comparison](../../data/post_marle_checkpoint_audit.json).
Offsets here are slot-relative; `game_object` denotes the serializer's object
argument, not a universal absolute RAM address.

| Slot offset | Confirmed storage | Remaining limit |
|---|---|---|
| `0x28..0x227` | 512-byte local/script-variable buffer pointed to by `game_object+4` | Individual variables depend on scene code; the seven changed bytes are not separately identified header scalars |
| `0xD57` | Byte at `game_object+0x1187`, mirrored from secondary buffer `+0x9AD` | Saved battle RNG-table index; complete consumer coverage and transport equivalence unproven |
| `0xD58` | Low byte of serialized u16 at `game_object+0x1188`, mirrored from secondary buffer `+0x9AE` | Participates in music requests; not established as the currently playing song |
| `0xD59` | High byte of the same serialized u16, mirrored from secondary buffer `+0x9AF` | Gameplay meaning unresolved; joint serialization does not establish a semantic u16 field |
| `0xFD0`, `0xFD1` | Separate 8-bit minimap discovery masks at `game_object+0x13FC/+0x13FD`; columns 6/7 of record 48 | Ordinary map `0x77` binding confirmed; exhaustive callers and cross-platform ownership unproven |
| `0x2054..0x2055` | Saved overworld Y-position working copy; u16 at US runtime address `0x020FCBE2` | Eight units per tile on decoded paths; not proven always current across all modes |
| `0x20B6` | Music-request history bitmask byte at `game_object+0x2490` | Request producer and menu consumer traced; full unlock policy and audible playback unproven |
| `0x20FA` | Battle-produced monster-encyclopedia registration byte at `game_object+0x24D4` | Ordinary identity path and display consumer traced; encounter-versus-defeat timing and special-ID mapping qualified |

Storage bindings do not establish safe normalization, disposal or transport.
These bytes remain unowned and fingerprint-bound. No post-Marle admission or
new write mask follows from this static audit.

The [consumer/producer follow-up](../../data/post_marle_metadata_semantics.json)
binds `D57` to battle working byte `0x26`, its conditional modulo-256 advance,
and a lookup table identical to SNES `C0FE00`. Event opcode `7F` uses a separate
RNG state. Opcode `EA` and a map path pass `D58` into the audio request subsystem;
queue behavior and all set/clear paths remain outside the audit.

The [minimap follow-up](../../data/post_marle_minimap_evidence.json) follows
position-derived bit setting and rendering for `FD0/FD1`. These are separate
column masks in a 12-column, 8-row record, not a semantic u16. The historical
comparison includes later forest traversal; it does not isolate Marle recovery.
The [world-coordinate follow-up](../../data/post_marle_world_coordinate_evidence.json)
traces `2054/2055` through byte bridges, a world-Y-times-eight producer and a
divide-by-eight consumer. Historical values agree with the two saved world Y
coordinates. Complete update timing and special modes remain unproven.
The [history-bitset audit](../../data/post_marle_history_bitsets.json) follows
music requests into `20B6` and battle registration into `20FA`, with menu consumers
for both. It does not establish all unlock rules or the exact historical call
that set either bit. Eight of the fifteen observed differences now have bounded
meanings; the other seven are saved script-local bytes whose individual meanings
remain unresolved. Adjacent `D59` was not one of those fifteen differences.

## Confirmed general-field offsets

`General.cs` exposes the following confirmed local offsets inside a DS slot: [SRC-08]
The Epoch size below includes its full native name record, described under
[character names](#confirmed-character-name-and-inventory-ranges).

| Local offset | Size | Meaning |
|---|---:|---|
| `0x027A` | 1 | Silver Points |
| `0x0287` | 1 | Cat Food |
| `0x0D08` | 16 bytes | Epoch / airship name |
| `0x0D38` | 1 | Party slot 1 |
| `0x0D39` | 1 | Party slot 2 |
| `0x0D3A` | 1 | Party slot 3 |
| `0x0D44` | 4 | Money |
| `0x0D48` | 4 | Save count |

### Active and inactive party IDs

`PartyIDConverter.cs` maps party value `0x80` to an empty UI selection. [SRC-11]

That historical UI/corpus observation does not make `0x80` the only valid inactive
byte. Active IDs are `0x00..0x06`; `0x80..0x86` retain the character identity with
the inactive bit set. The native removal handler at `0x021068C8` shifts active
entries and ORs `0x80` into the vacated slot at `0x02106934`. The inactive operation
at `0x0210685C` similarly retains the low character bits. ARM9 lookup `0x0202A7FC`
scans all three active positions without stopping at an inactive byte; lookup
`0x0202A84C` scans the full nine-entry roster. See the independent
[DS rescue-scene producer and consumer evidence](../../data/ds_rescue_scene_evidence.json).

Adapters preserve native positions and bytes while omitting valid inactive IDs
from the active-name list. An inactive identity may duplicate another roster
entry. `0x87..0xFF` remain unknown. The `*.default` profiles write only the template's
active positions, preserving inactive holes and retained identities; the campaign
profiles write the source's whole roster. The [rescue validation](../implementation/rescue-progression-evidence.md) records
native departure and bounded checkpoint save/reload evidence. This encoding
contract alone does not authorize broader party or progression transport.

Silver Points and Cat Food also exist on SNES at slot `0x655` and `0x662`.
Both lie in the event buffer (`0x228..0x427`), so the campaign profiles carry
them with the story; the `*.default` profiles preserve both. Separate guarded
[Silver Points profiles](../implementation/silver-points-transport-validation.md)
transfer only the balance between reviewed early-fair families. The [fair-history audit](../implementation/fair-history-validation.md)
records shared mechanics and unresolved household coupling.

## Confirmed character-name and inventory ranges

`ViewModel.cs` builds DS slot views from these local offsets: [SRC-09]

### Character-related
- 7 character status blocks starting at `0x045C`, stride `96`
- 7 character name entries starting at `0x0C98`, stride `16`

`Character.cs` reads only ten bytes [SRC-16], but the native USA/EU/JP serializer
and name-entry confirmation copy **all 16 bytes** per name. USA/EU
English/French entry uses six positions (cursor indices 0–5); JP entry uses five
(indices 0–4). French default “Chrono” occupies
12 bytes. Names combine Shift_JIS with custom French keyboard codes
`85 02..85 30`, mapped to accented Latin letters and Œ/œ by the native renderer.
The converter reads and writes the complete field; it does not interpret the
last six bytes as an opaque tail. [French codec evidence](../../data/ds_french_name_validation.json).

Japanese DS uses ordinary Shift_JIS kana/kanji in the same full record. Both
serializers write runtime language to slot `0x2208` (u32); the JP loader also
restores it, while USA/EU loaders do not. Settings store the same word at `+0x2C`
(file `0x7854`): `0` Japanese, `1` English, `3` French on USA/EU. These fields
remain template-owned. [JP evidence](../../data/ds_japan_validation.json).

Canonical empty names use five ASCII spaces followed by zero padding; all-zero
name output truncated a converted trial response at its name token. Name
decoding treats entirely ASCII-space payloads as canonical empty while retaining
spaces in nonblank names. This is specific to name fields, not generic text.
See [name-codec validation](../implementation/name-codec-validation.md) for the
normal-save, reload and corrected dialogue evidence and its limits.

### Character status fields

US DS cartridge-load observations corrected the earlier archive interpretation;
see [runtime mapping corrections](../implementation/runtime-mapping-corrections.md).
Offsets below are relative to `0x045C + i*0x60`.

| Offset | Size | Current meaning |
|---|---:|---|
| `+0x08` | 2 | Effective max HP, including equipment effects |
| `+0x0A` | 2 | Current HP |
| `+0x0C` | 2 | Max MP |
| `+0x0E` | 2 | Current MP |
| `+0x10` | 2 | Base max HP before equipment effects |
| `+0x12..+0x18` | 7 | Base power, stamina, speed, magic, accuracy, evasion, magic defense |
| `+0x19` | 1 | Level |
| `+0x1C` | 4 | Total EXP, cap 9,999,999 |
| `+0x20` | 4 | Total TP |
| `+0x32/+0x34/+0x36/+0x38` | 2 each | Weapon, armor, helmet, accessory |
| `+0x3A` | 2 | EXP remaining to next level |
| `+0x3C` | 2 | TP remaining to next tech |
| `+0x3E..+0x43` | 6 | Growth baselines: power, stamina, accuracy, evasion, magic, magic defense |
| `+0x44..+0x4C` | 9 | Current power, stamina, speed, magic, accuracy, evasion, magic defense, attack, defense |

There is no level-copy field. `+0x18`, `+0x4A`, and `+0x4B` are
not accuracy/evasion fields; their meanings are listed above. See
[character validation](../implementation/character-fidelity-validation.md) for
ROM and controlled battle evidence, including the base/effective HP distinction.
These observations do not independently establish every region or every
unmapped status byte.

### Learned techs and magic access

| Slot offset | Length | Meaning |
|---|---:|---|
| `0x0C68` | 7 | Learned single-tech counts, 0..8 |
| `0x0C6F` | 7 | Single masks, eight MSB-first bits per character |
| `0x0C76` | 15 | Dual groups, upper three bits owned |
| `0x0C85` | 15 | Triple groups, upper bit owned |
| `0x0408` | 1 | Magic access, low seven character bits owned |

Counts, learned masks, magic access, and character TP transfer together only
with confirmed valid state and representable loadouts. Unrelated bits remain
from the target. See [character evidence](../implementation/character-fidelity-validation.md).

### Inventory-related

Each inventory entry is 4 bytes: `u16le id`, `u8 count` at `+2`, and an opaque
byte at `+3` that the writer preserves. Direct ARM9 count consumers at
`0202C188/0202C198/0202C1A4` use byte accesses and cap quantities at 99.
This supersedes the reference editor's `u16 count` interpretation. [SRC-12]

The editor groups them into these ranges: [SRC-09]

| Category | Start | Entry count | Entry size |
|---|---:|---:|---:|
| Weapons | `0x06FC` | 111 | 4 |
| Armors | `0x08B8` | 50 | 4 |
| Helmets | `0x0980` | 39 | 4 |
| Accessories | `0x0A1C` | 59 | 4 |
| Items | `0x0B08` | 43 | 4 |
| Important items | `0x0BB4` | 45 | 4 |

### Shared consumable and key IDs

DS `0x4001..0x4013` correspond to SNES consumables `0xBD..0xCF`.
DS `0x5001..0x5018` correspond to SNES keys `0xD0..0xE7`; the first five
are Petal, Fang, Horn, Feather, and Seed, and `0x5007` is Pendant (`0xD6`).
The executable legacy-ID converter at `0x02040238` and both ROM name tables
establish this correction to the old sequential key boundary. The corrected
mapping applies to defaults too. See
[inventory evidence](../../data/inventory_transport_evidence.json).

The strict `source_inventory` and Cathedral profiles require raw source and
target inventory validation. They reject unsupported/DS-only IDs, duplicates,
half-empty entries, wrong-category IDs, counts above 99, and nonzero fourth bytes
in ordinary arrays. The key array and every fourth byte remain preserved. Other
default merge/reverse policy remains as described in the
[inventory contract](../implementation/inventory-merge-design.md).

## What is confirmed vs not confirmed

### Confirmed
- visible slot base: `0x28`
- slot stride: `0x2800`
- slot-local checksum rule
- format marker string
- 3 visible slots
- money, save count, party, silver points, cat food, airship name
- name storage area
- item-category block ranges
- per-item entry size and count field size
- corrected status subset above, forward item crosswalk, and timer plus mirror
- map and packed position on the read side; the campaign profiles copy the location tuples of world and save-point saves

### Not confirmed enough for production mapping
- complete semantics of the status blocks at `0x045C + i*96`
- general DS-native story/event semantics outside the shared event buffer and the DS bytes the campaign profiles derive
- location write safety outside the world and save-point saves the campaign profiles admit
- exact meaning of all bytes before absolute `0x28`
- exact meaning of any bytes beyond the 3 visible slot blocks
- complete treatment of DS-only item/equipment state beyond explicit reverse losses

## Hard safety rule for the writer

When writing DS output:
1. preserve every input byte by default,
2. modify only bytes whose ownership is explicitly assigned to the converter,
3. recompute only the target slot checksum,
4. keep all non-target slots byte-identical,
5. keep the header and unknown tail byte-identical,
6. if input is `.dsv`, update only the raw save payload before re-wrapping.

## Implementation

The [DS adapter](../../src/saveconv/games/chrono_trigger/adapters/ds.py) defines
native parsing and checksum APIs. The [DSV adapter](../../src/saveconv/games/chrono_trigger/adapters/ds_dsv.py)
handles wrapper validation and rewrapping separately; the
[writer](../../src/saveconv/games/chrono_trigger/writers/ds_slot_writer.py)
applies the explicit plan.

## Capability-profile ownership

The conservative compatibility profile `chrono_trigger.ds.safe_v1` owns:
- target slot checksum
- target slot character names
- target slot Epoch name
- target slot party members
- target slot money
- target slot save count

The broader `chrono_trigger.ds.default` profile also owns the corrected
character subset, template-aware inventory merging, and timer plus mirror.
Confirmed learned-tech state, TP totals/countdowns, and magic access transfer
together when all loadouts are representable; opaque bits remain preserved.
Story, map/era/position, party availability, and unmapped bytes remain preserved.
The campaign profiles, the defaults since October 17, 2026, also carry the source's
event buffer, location tuples, roster, joined mask, key items and Epoch state, and
derive the DS join and era bytes. See the [mapping matrix](../overview/mapping-matrix.md) for the full boundary.

## Player preferences (M46)

The settings-screen preferences are slot `D7E–D89`, **not** `D5C–D7D` (menu state).
USA serializer `0202CDC8–0202CDD4` calls `0202CFFC` to copy 12 bytes from game
object `+880`; pointer `020708D0` exposes that record. Overlay 12 getters/setters
at `02138248–02138760` establish the masks below.

| Slot field | Encoding | Transfer |
|---|---|---|
| `D7E & 07` | Battle speed index 0–7, displayed 1–8 | Exact |
| `D7E & 40` | Active=0, Wait=1 | Invert for SNES |
| `D7E & 20` | Menu memory on=0, off=1 | Invert for SNES |
| `D7F & 38` | Battle-message speed index 0–7, shifted 3 | Exact |
| `D7F & 07` | Window background 0–7 (displayed design 1–8) | Exact |
| `D7F & C0` | Two negative battle/tech memory flags | Invert each for SNES |
| `D80 & 03` | Battle memory selector, 0 off / 1 actions / 2 commands / 3 all | Derived as `(~(D7F >> 6)) & 3` on SNES import |
| `D80 & 04` | Status bars: on=0/off=1 | Destination-owned |
| `D80 & 18` | Gauge style index, shifted 3 | Destination-owned; SNES equivalence unproved |
| `D80 & 80` | DS/classic screen mode | Destination-owned |
| `D7E & 80` | Control-scheme choice | Destination-owned |
| `D82–D89` | Button bindings; movement is derived from bindings | Destination-owned; differing action sets |
| `D80 & 60` | Shortcut assignment selector, shifted 5 | Destination-owned |
| `D81` | Help-message selection | Destination-owned |
| `2208` | Per-slot language; existing region-specific semantics | Destination-owned |

The Movies option getter (`02138424`) reads a separate setting through
`02073888 + 18C`; its complete slot storage is not confirmed here. It is not
write-owned. Unused bits and all menu-state bytes also remain untouched.
Only `D7E:67`, `D7F:FF`, `D80:03` are owned. Current DS-only preferences are not
replaced from restoration files. [Evidence](../implementation/m46-options-validation.md).

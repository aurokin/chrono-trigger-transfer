# File Format — Chrono Trigger SNES

This file is normative for the SNES adapter.

Retail Japanese SFC uses this same container and owned field layout. Its names
use a different glyph table; select `--snes-version japan`, never infer region
from checksums or apparently valid text. [M36](../implementation/japanese-sfc-validation.md)
records the ROM span/table mapping, native corpus and qualification.

## Canonical input

Use raw SRAM files:
- `.srm`
- raw `.sav`

Do **not** use emulator savestates as the primary input format.

## Confirmed file-level structure

Data Crystal documents the Chrono Trigger SNES SRAM file as `0x2000` bytes total with:
- Slot 1 at `0x0000`, length `0x0A00`
- Slot 2 at `0x0A00`, length `0x0A00`
- Slot 3 at `0x1400`, length `0x0A00`
- Last-save marker at `0x1FE0`
- Three 16-bit slot checksums at `0x1FF0`..`0x1FF5` [SRC-04]

Data Crystal also lists Chrono Trigger SNES as using `SRAM 8 KiB`. [SRC-03]

`EpochEditor` independently uses the same file size, slot size, checksum region,
party offsets, save-count offset, and gold offset. [SRC-17]

The USA ROM's title gates New Game+ on nonzero SRAM `$30:7FE2` (raw `0x1FE2`),
independently of the slots and last-save marker. Native completion sets `FF` there;
New Game+ initialization separately sets slot event `0x1CF&10` (slot `0x7D2`).
The campaign carries that event bit and preserves the global title gate by default.
The opt-in `--unlock-new-game-plus` planner owns file byte `0x1FE2` and sets it to
`FF` only when zero and the source proves a clear. It is outside all slot checksum
spans; native completion changed only this byte, with no checksum changes. ROM spans,
hashes and native before/after SRAM observations are in
[title evidence](../../data/ngplus_title_evidence.json).

## Confirmed slot structure

Per Data Crystal, each save slot is `0x0A00` bytes and includes at least the following fields: [SRC-04]

| Local offset | Length | Meaning |
|---|---:|---|
| `0x000` | 256 | Item Type array |
| `0x100` | 256 | Item Count array |
| `0x200` | 560 | Seven playable character blocks (`7 * 0x50`) |
| `0x580` | 3 | Active party members |
| `0x59C` | 1 | Save count |
| `0x5B0` | 48 | Name area (`8 * 6`) |
| `0x5E0` | 3 | Gold |
| `0x5E3` | 6 | Clock counters: frames, seconds, minute ones/tens, hour ones/tens |
| `0x5E9` | 1 | Clock overflow flag; nonzero displays `99:59` |
| `0x5F3` | 2 | World |
| `0x5F5` | 2 | Player X/Y |
| `0x655` | 1 | Silver Points (event `0x52`) |
| `0x662` | 1 | Cat Food (event `0x5F`) |

Silver Points and Cat Food are confirmed by independent SNES/DS script and
interpreter traces in the [fair-history audit](../implementation/fair-history-validation.md).
Normal reward paths cap both at 200. The adapters expose their raw byte values.
Both bytes lie in the event buffer (`0x603..0x802`), so the campaign profiles
(the defaults) carry them with the story; the `*.default` profiles preserve both
target fields. Separate guarded
[Silver Points profiles](../implementation/silver-points-transport-validation.md)
transfer the balance between reviewed early-fair families. Cat Food is not
DS-exclusive.

## Inventory semantics

The `0x000` ID and `0x100` quantity arrays contain 256 paired byte entries.
They store bag inventory, excluding equipped copies; equipment changes add the
old item to the bag and remove the new item. Do not subtract equipment again.

Shared consumables are IDs `0xBD..0xCF`. IDs `0xD0..0xE7` map to the DS key
category, including Petal/Fang/Horn/Feather/Seed at `0xD0..0xD4`. Pendant `0xD6`
maps to DS `0x5007`. Direct DS legacy-ID conversion and both ROM name tables
correct the earlier five-entry category shift; see
[inventory evidence](../../data/inventory_transport_evidence.json).

The strict `source_inventory` and Cathedral profiles require nonempty entries to
have a supported ID and count `1..99`, without duplicates or half-empty pairs.
They preserve every template key entry's ID/count bytes and physical position.
The fingerprint's ordered key projection is a hash-only normalization; it does
not move template keys during writing. Default reverse inventory retains its
existing replacement policy for ordinary items and preservation of key/unknown
entries; consult the [inventory contract](../implementation/inventory-merge-design.md).

## Confirmed character block structure

Each playable SNES character block is `0x50` bytes. The table combines the
original source [SRC-04] with local editor corroboration correcting max MP and
equipment order; see [runtime mapping corrections](../implementation/runtime-mapping-corrections.md).

| Local offset within character block | Length | Meaning |
|---|---:|---|
| `0x00` | 1 | Name ID |
| `0x01` | 1 | Character ID |
| `0x03` | 2 | Current HP |
| `0x05` | 2 | Base max HP before equipment effects |
| `0x07` | 2 | Current MP |
| `0x09` | 2 | Max MP |
| `0x0B` | 1 | Base Power |
| `0x0C` | 1 | Base Stamina |
| `0x0D` | 1 | Base Speed |
| `0x0E` | 1 | Base Magic |
| `0x0F` | 1 | Base Hit |
| `0x10` | 1 | Base Evade |
| `0x11` | 1 | Base Magic Defence |
| `0x12` | 1 | Level |
| `0x13` | 3 | Experience |
| `0x16` | 3 | Total TP |
| `0x27` | 1 | Helmet |
| `0x28` | 1 | Armor |
| `0x29` | 1 | Weapon |
| `0x2A` | 1 | Accessory |
| `0x2B` | 2 | EXP remaining to next level |
| `0x2D` | 2 | TP remaining to next tech |
| `0x2F` | 1 | Power growth baseline |
| `0x30` | 1 | Stamina growth baseline |
| `0x32` | 1 | Accuracy growth baseline |
| `0x33` | 1 | Evasion growth baseline |
| `0x34` | 1 | Magic growth baseline |
| `0x35` | 1 | Magic-defense growth baseline |
| `0x36` | 1 | Current Power |
| `0x37` | 1 | Current Stamina |
| `0x38` | 1 | Current Speed |
| `0x39` | 1 | Current Magic |
| `0x3A` | 1 | Current Hit |
| `0x3B` | 1 | Current Evade |
| `0x3C` | 1 | Current Magic Defence |
| `0x3D` | 1 | Current Attack |
| `0x3E` | 1 | Current Defence |
| `0x3F` | 2 | Effective max HP, including equipment effects |

The separate base/effective HP fields and level-growth baselines are explained
in [character validation](../implementation/character-fidelity-validation.md).

## Learned techs and magic access

Slot `0x0430` holds seven learned counts, `0x0437` seven single masks,
`0x043E` fifteen dual-group masks, and `0x044D` fifteen triple-group masks.
Magic access is slot `0x07E3`, low seven bits. Single masks are MSB-first;
dual groups own their upper three bits and triple groups their upper bit.
The converter retains all unrelated bits and transfers the coupled state only
with confirmed valid counts/TP and representable character loadouts. See
[character evidence](../implementation/character-fidelity-validation.md).

## Checksum behavior

The open-source SNES save editor loads Chrono Trigger SNES saves as **3 slots of `0x0A00` bytes** and recomputes each checksum into the `0x1FF0` area. `EpochEditor` independently corroborates the same checksum location and slot-local read model. [SRC-06] [SRC-17]

### Checksum algorithm

For each slot:
1. iterate over the slot as little-endian 16-bit words from the last aligned word (`slot_end - 2`) back to the slot start,
2. maintain a running unsigned sum,
3. if the running sum exceeds `0xFFFF`, subtract `0xFFFF` before adding the next word,
4. write the final `checksum & 0xFFFF` into that slot’s checksum entry at `0x1FF0 + slot_index * 2`. [SRC-06]

That reverse iteration order is intentional and should match the reference pseudocode and editor behavior.

See the [algorithm/source guide](../appendices/pseudocode.md) for implementation links.

## Name encoding

The SNES save stores names as **8 C-style strings of 6 bytes each**. [SRC-04]

The pinned US dialogue renderer expands at most five encoded glyphs; the sixth
byte is terminator capacity. Empty names need a nonzero blank spelling:
`FF FF FF FF FF 00`, observed in a native save. A first-byte `00` violates the
native naming invariant and underflows the dialogue substring counter. The
encoder therefore rejects more than five glyphs and uses the native spelling
for canonical empty names. Ordinary spaces remain `EF`; both `EF` and `FF` draw
blank glyphs in the audited dialogue path. See the
[name-codec evidence](../../data/snes_name_codec_validation.json) for the pinned
routine hashes, failed runtime, and corrected-output checks.

Data Crystal’s Chrono Trigger text table is the best practical source found for decoding those bytes. It documents:
- space as `0xEF`,
- printable A–Z / a–z / 0–9 mappings,
- punctuation,
- common tokens such as built-in name shortcuts. [SRC-05]

### Practical rule for the coding agent

Implement a **name-safe decoder**, not a full script decoder.

For save-name purposes, support:
- A–Z
- a–z
- 0–9
- space
- `. , ! ? : ' &`
- ellipsis
- known built-in name tokens when encountered

Unknown bytes should not crash parsing. Use either:
- a replacement placeholder such as `�`, or
- an escaped form such as `<0xXX>` in debug mode.

## Numeric interpretation

Use little-endian numeric reads for multi-byte scalar fields unless a field-specific source contradicts that. The open-source SNES editor uses little-endian 16-bit word reads in its checksum logic. [SRC-06]

The clock is an exception: its six counters have respective limits
`60, 60, 10, 6, 10, 10`. A seventh byte records overflow. Conversion drops
fractional seconds, caps at `99:59:59`, and clears the overflow flag when writing
a representable time. See the ROM-backed evidence in
[runtime mapping corrections](../implementation/runtime-mapping-corrections.md).

### Active and inactive party IDs

`EpochEditor` also treats `0x80` as the empty-party sentinel in SNES SRAM party slots. [SRC-17]

That historical UI convention is narrower than the native encoding. Active IDs
are `0x00..0x06`; `0x80..0x86` retain the same character identity with the inactive
bit set. Removal at `C28CA2` shifts active entries and ORs `0x80` into the vacated
slot at `C28CB7`; `C28CF7` marks an existing roster occurrence inactive. See the
[rescue-scene producer evidence](../../data/snes_rescue_scene_evidence.json).
The roster rebuild at `C2816A` skips high-bit entries while scanning the roster;
see the [roster consumer evidence](../../data/story_roster_static_evidence.json).

Adapters omit valid inactive entries from the active-name list but retain all
native bytes and positions, including inactive holes and repeated inactive
identities. `0x87..0xFF` remain unknown. The `*.default` profiles reorder only the
same active members at the template's active positions; they never change `0x84`
into `0x80`. The campaign profiles write the source's whole roster. [Rescue evidence](../implementation/rescue-progression-evidence.md)
records native departure save/reload on both platforms and separate bounded
converted acceptance. The encoding alone does not authorize membership changes.

## Implementation

The [SNES adapter](../../src/saveconv/games/chrono_trigger/adapters/snes.py)
defines parsing, checksum and name-codec APIs. Conversion uses the selected-slot
writer; the all-slot checksum helper is not permission to repair other slots.

## Things the SNES adapter can expose confidently

- slot bytes
- party order
- names
- gold
- save count
- timer bytes
- world / coordinates
- raw character blocks
- raw inventory arrays

## Things the SNES adapter should expose as raw, not over-interpret yet

- any field not explicitly listed in this file
- story flags unless and until a dedicated mapping is added
- higher-level semantics derived from undocumented bits

## Player preferences (M46)

Slot `590–59B` is the saved preference/control record. Native unpack/pack code:
USA ROM `C292F4–C293A7`; config row-to-variable table `C2C4F9`.

| Slot field | Encoding | Transfer |
|---|---|---|
| `590 & 07` | Battle speed index 0–7, displayed 1–8 | Exact |
| `590 & 40` | Active=1, Wait=0 | Invert for DS |
| `590 & 20` | Menu cursor memory on=1 | Invert for DS |
| `591 & 38` | Message-speed index 0–7, shifted 3, displayed 1–8 | Exact |
| `591 & 07` | Window background 0–7 | Exact |
| `591 & 40`, `591 & 80` | Save Battle / Save Skill cursor flags, on=1 | Invert each for DS; synchronize DS selector |
| `592 & 03` | Battle gauge: Off/1/2 | Retain destination; visual equivalence to DS layouts unproved |
| `590 & 08` | Sound: stereo=0, mono=1 | Retain destination; no DS menu counterpart established |
| `590 & 10` | Custom control selection | Retain destination |
| `593–59B` | Native control record, action set differs from DS | Retain destination |
| `590 & 80` | Extra Battle Speed toggle | Retain destination; cross-platform meaning unconfirmed |

Only masks `590:67` and `591:FF` are write-owned by the options planner. Other
flags, control bindings and the entire `592` byte stay the destination's.
[Evidence and qualifications](../implementation/m46-options-validation.md).

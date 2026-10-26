# SNES Name Encoding Notes

This appendix is intentionally practical. It is for **save-name decoding/encoding**, not for full script extraction.

## What is confirmed

Data Crystal documents:
- the name block as `8 * 6` bytes in each SNES slot,
- Chrono Trigger’s custom text table,
- space as `0xEF`,
- printable A–Z / a–z / 0–9 entries,
- punctuation,
- several tokenized name strings. [SRC-04] [SRC-05]

## Supported save-name mappings

### Basic single-byte glyphs
- `A`–`Z` → `0xA0`–`0xB9`
- `a`–`z` → `0xBA`–`0xD3`
- `0`–`9` → `0xD4`–`0xDD`
- `!` → `0xDE`
- `?` → `0xDF`
- `` ` `` → `0xE1`
- `'` → `0xE2` / `0xE7`
- `:` → `0xE3`
- `&` → `0xE4`
- `.` → `0xE8`
- `,` → `0xE9`
- space → `0xEF`
- `...` / ellipsis token → `0xF1` [SRC-05]

### Known special tokens that may appear in names or debug displays
- `0x13` = `Crono`
- `0x14` = `Marle`
- `0x15` = `Lucca`
- `0x16` = `Robo`
- `0x17` = `Frog`
- `0x18` = `Ayla`
- `0x19` = `Magus`
- `0x1E` = `Nadia`
- `0x20` = `Epoch` [SRC-05]

## Encoding policy for the converter

### Decode
For SNES→Unicode decoding:
1. read at most five glyph positions, stopping earlier at `0x00`,
2. map known bytes through the table,
3. map unknown bytes to replacement text or debug escape,
4. trim trailing nulls/spaces for display.

### Encode
For Unicode→SNES encoding:
1. prefer direct single-byte mappings,
2. encode `...` as one ellipsis glyph,
3. reject unsupported characters or more than five encoded glyphs,
4. encode canonical empty as five `FF` blank glyphs,
5. null-pad the six-byte field, retaining terminator capacity.

The planner preserves an unrepresentable destination name and reports explicit
loss; it does not silently replace characters with `?` or truncate. Coupled
history profiles reject a lossy player-state plan. Built-in script/name tokens
are decoded but are not emitted as a shortcut by the encoder.

The [name-codec validation](../implementation/name-codec-validation.md) records
why an all-zero name is unsafe and why the runtime limit is five glyphs despite
the six-byte storage field. `FF` and `EF` are both blank in the audited dialogue
font; ordinary spaces still encode as `EF`.

## Why not implement the whole script codec now?

The full text table includes many tokenized syllables and script conveniences that are useful for ROM text but not necessary for save-name handling. A smaller, safer encoder is less error-prone for this converter.

## Useful boundary cases

- `Crono`
- `Marle`
- `Ayla`
- `R-66Y` (unsupported hyphen is an explicit loss)
- `Lucca!` (six glyphs is an explicit loss)
- `Robo?`
- empty name (nonzero native blank spelling)
- five-glyph custom name, including a single-glyph ellipsis token
- name with unsupported Unicode

## Japanese Super Famicom (M36)

Select `--snes-version japan` explicitly. The retail kana font uses `FF` for
blank, single-byte voiced/semi-voiced kana, and `FD/FE` for `魔/王`. The limit
is five glyphs plus terminator. The native name normalizer trims trailing `FF`
and the fixed-width renderer advances 12 pixels. The ROM-derived mapping is in
`saveconv.games.chrono_trigger.snes_japanese`; [M36 evidence](../implementation/japanese-sfc-validation.md)
records both 96-entry keyboard pages and the glyph-plane addresses. Unsupported
codes remain placeholders and provisional. USA tokens are not interpreted as JP
kana. The wave glyph uses U+301C (DS Shift_JIS 8160), not U+FF5E.
No byte-level heuristic can resolve all USA/JP name ambiguity.

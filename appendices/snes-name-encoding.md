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

## Recommended support set for v1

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
1. stop at `0x00` if encountered as C-string terminator,
2. map known bytes through the table,
3. map unknown bytes to replacement text or debug escape,
4. trim trailing nulls/spaces for display.

### Encode
For Unicode→SNES encoding:
1. prefer direct single-byte mappings,
2. optionally support built-in special tokens only if explicitly requested,
3. reject unsupported characters in strict mode,
4. otherwise replace unsupported characters with `?`,
5. null-pad to 6 bytes.

## Why not implement the whole script codec now?

The full text table includes many tokenized syllables and script conveniences that are useful for ROM text but not necessary for save-name handling. A smaller, safer encoder is less error-prone for this converter.

## Suggested minimal test cases

- `Crono`
- `Marle`
- `Ayla`
- `R-66Y` (should fail or normalize depending on policy)
- `Lucca!`
- `Robo?`
- empty name
- 6-character custom name
- name with unsupported Unicode


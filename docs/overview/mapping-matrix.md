# Mapping Matrix

This matrix separates what is ready now from what is blocked.

## Legend

- **Confirmed** — backed directly by current sources in this folder
- **Provisional** — likely correct, but needs one or more fixture checks
- **Blocked** — insufficient mapping to ship safely

## SNES → DS field matrix

| Domain | SNES source | DS target | Status | Notes |
|---|---|---|---|---|
| Save count | `0x59C` (1 byte) | `0x0D48` (u32) | Confirmed | Direct numeric widening |
| Gold | `0x5E0` (3 bytes) | `0x0D44` (u32) | Confirmed | Clamp to DS-safe range if needed |
| Party slot 1 | `0x580` | `0x0D38` | Confirmed | Current DS corpus corroborates playable roster ordering and `0x80` empty padding marker |
| Party slot 2 | `0x581` | `0x0D39` | Confirmed | Same verified roster ordering as slot 1 |
| Party slot 3 | `0x582` | `0x0D3A` | Confirmed | Same verified roster ordering as slot 1 |
| Character names (7) | `0x5B0 + i*6` | `0x0C98 + i*16` | Confirmed | Decode SNES text, encode Shift_JIS up to 10 bytes |
| Epoch name | `0x5B0 + 7*6` | `0x0D08` | Confirmed | Treat as separate name field on DS |
| Silver Points | no confirmed SNES mapping in this folder | `0x027A` | Blocked | DS target known; SNES source not confirmed here |
| Cat Food | no known SNES equivalent | `0x0287` | Blocked | DS-only / preserve |
| Character level | `0x200 + i*0x50 + 0x12` (u8) | `0x045C + i*96 + 0x0C` (u16le) | Confirmed | Widened to u16; level_copy mirror at +0x0E |
| Character HP | `0x200 + i*0x50 + 0x0A` (u16le) | `0x045C + i*96 + 0x08` (u16le) | Confirmed | max_hp mirror at +0x10 |
| Character base stats | 6 u8 at `+0x0B..+0x10` | 6 u8 at `+0x12..+0x15,+0x18..+0x19` | Confirmed | Direct byte copy |
| Character current stats | 6 u8 at `+0x36..+0x3B` | 6 u8 at `+0x44..+0x47,+0x4A..+0x4B` | Confirmed | Direct byte copy |
| Character equipment | 4 u8 at `+0x27..+0x2A` | 4 u16le at `+0x32..+0x38` | Confirmed | SNES u8→DS u16 via category-prefix crosswalk |
| Character experience | `+0x15` (u24le) | `+0x1C` (u32le) | Provisional | Direct widening candidate; preserved in the current default profile |
| Character MP | `+0x0E` (u16le) | unknown | Blocked | DS MP offset not located |
| Weapons inventory | `0x000 + 0x100` flat arrays | `0x06FC`, 111 × 4B | Confirmed | Identity crosswalk; template-aware merge implemented in the default migration profile |
| Armor inventory | same flat arrays | `0x08B8`, 50 × 4B | Confirmed | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Helmet inventory | same flat arrays | `0x0980`, 39 × 4B | Confirmed | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Accessories inventory | same flat arrays | `0x0A1C`, 59 × 4B | Confirmed | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Consumable items | same flat arrays | `0x0B08`, 43 × 4B | Confirmed | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Key items | same flat arrays | `0x0BB4`, 45 × 4B | Confirmed | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Play time | `0x5E3` (6-byte h/m/s) | `0x0D4C` (u32le seconds) | Confirmed | Mirror at `0x21E8`; sub-second precision lost |
| Map ID | `0x5F3` (u16le) | `0x0428` (u16le) | Provisional | DS read-side field is corroborated on checksum-valid slots, but SNES->DS write remains preserve-target until world/era splitting is resolved |
| World / era | `0x5F3` | partially mapped | Provisional | Only 3 of ~7 era values confirmed |
| X/Y position | `0x5F5` | `0x042A` packed `X | (Y << 8)` | Provisional | DS read-side field is corroborated on checksum-valid slots; SNES->DS write remains preserve-target until CT-012 closes |
| Story / event flags | not confirmed here | not confirmed here | Blocked | Needs dedicated reverse engineering |

## Current default migration write set

The default migration profile (`chrono_trigger.ds.default`) now owns:

- target slot checksum
- target slot save count
- target slot money
- target slot character-name buffers
- target slot Epoch-name buffer
- target slot active-party bytes
- target slot character status fields for level, HP, base stats, current stats, and equipment
- target slot inventory arrays through template-aware merge when a decoded target template inventory is available
- target slot timer + mirror

Operator-facing reports should summarize that owned surface through
`outcome_summary.transferred`. The lower-level `mapped_fields` array is still
useful for debugging exact planner output, but it is no longer the first
surface users should read.

Legacy internal profile ids:

- `chrono_trigger.ds.safe_v1`: conservative compatibility/debug profile that owns only names, resources, and party
- `chrono_trigger.ds.safe_v2`: compatibility alias for the current default migration write surface

Integrated but still blocked behind preservation boundaries:
- target slot map/world word (DS field is confirmed on read, but source world word still carries unresolved era semantics)
- target slot packed X/Y position (DS field is confirmed on read, but write ownership remains blocked)

## Preserve-only set (all current DS migration profiles)

The converter preserves these without attempting semantic edits:

- DS header bytes
- other DS slots
- DS-only feature state (Arena, Lost Sanctum, Dimensional Vortex)
- character EXP (still provisional)
- character MP (DS offset unknown)
- story/event flags (not mapped)
- world/map word (DS field confirmed on read, but still mixed with unresolved source era semantics for writes)
- era indicator (partially mapped, not written)
- X/Y position (DS field confirmed on read, but not written)
- unknown tail bytes
- `.dsv` footer metadata except what must change to reflect new raw payload size/wrapping

Operator-facing reports should surface this through
`outcome_summary.preserved` and `outcome_summary.blocked`, then let diagnostics
drill into `preserved_target_features` and `blocked_field_groups` only when
needed.

## Suggested controlled-fixture tasks

### Party verification
CT-009 is complete. Current evidence spans the Deth Guild raw save, Reddit / Google Drive raw save, multiple GameFAQs extractions, the GBAtemp JP save, and the earlier local before/after pair. Remaining work around the party region is limited to adjacent unknown metadata, not roster ordering itself.

### Name verification
Rename one character at a time in DS, export raw saves, and confirm:
- buffer length,
- termination behavior,
- unaffected bytes in the 16-byte stride.

### Inventory verification
Add exactly one item in DS, export raw save, and diff the category ranges to confirm ID table expectations.



## Mismatch handling classes

Every row in this matrix should eventually carry one of these handling classes in code, even if the markdown table stays concise:
- `exact`
- `derived`
- `defaulted`
- `preserve_target`
- `lossy`
- `ambiguous`
- `blocked`

### Current Chrono Trigger examples
- DS-only side-content state during SNES → DS: `preserve_target`
- Arena/Lost Sanctum/Dimensional Vortex during future DS → SNES: `lossy`
- gold overflow when moving into a smaller target range: `lossy`
- long names that exceed target encoding/length: `lossy` or `ambiguous` depending on policy
- party mapping in the default DS migration surface: `exact`
- inventory crosswalk entries with multiple plausible targets: `ambiguous`

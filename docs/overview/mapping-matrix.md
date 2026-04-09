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
| Party slot 1 | `0x580` | `0x0D38` | Provisional | DS party bytes confirmed; ID `0 = Crono` corroborated by real-save diff, full roster still needs controlled fixtures |
| Party slot 2 | `0x581` | `0x0D39` | Provisional | ID `2 = Lucca` corroborated by real-save diff, but pair was contaminated by extra changes |
| Party slot 3 | `0x582` | `0x0D3A` | Provisional | ID `4 = Frog` corroborated by real-save diff, but pair was contaminated by extra changes |
| Character names (7) | `0x5B0 + i*6` | `0x0C98 + i*16` | Confirmed | Decode SNES text, encode Shift_JIS up to 10 bytes |
| Epoch name | `0x5B0 + 7*6` | `0x0D08` | Confirmed | Treat as separate name field on DS |
| Silver Points | no confirmed SNES mapping in this folder | `0x027A` | Blocked | DS target known; SNES source not confirmed here |
| Cat Food | no known SNES equivalent | `0x0287` | Blocked | DS-only / preserve |
| Character stat blocks | `0x200 + i*0x50` | `0x045C + i*96` | Blocked | SNES side known, DS block semantics not mapped |
| Weapons inventory | raw item arrays | `0x06FC ..` | Blocked | DS block range known, ID crosswalk missing |
| Armor inventory | raw item arrays | `0x08B8 ..` | Blocked | same |
| Helmet inventory | raw item arrays | `0x0980 ..` | Blocked | same |
| Accessories inventory | raw item arrays | `0x0A1C ..` | Blocked | same |
| Consumable items | raw item arrays | `0x0B08 ..` | Blocked | same |
| Important items | raw item arrays | `0x0BB4 ..` | Blocked | same |
| Play time | `0x5E3` | unknown | Blocked | DS timer field not confirmed |
| World / era | `0x5F3` | unknown | Blocked | DS counterpart not confirmed |
| X/Y position | `0x5F5` | unknown | Blocked | DS counterpart not confirmed |
| Story / event flags | not confirmed here | not confirmed here | Blocked | needs dedicated reverse engineering |

## Current v1-safe default write set

The converter should own exactly these DS writes in v1:

- target slot checksum
- target slot save count
- target slot money
- target slot character-name buffers
- target slot Epoch-name buffer

Party bytes remain outside the default write set until the roster-ID fixture verification is complete.

## Preserve-only set in v1

The converter should preserve these without attempting semantic edits:

- DS header bytes
- other DS slots
- DS status blocks
- DS inventory blocks
- DS-only feature state
- unknown tail bytes
- `.dsv` footer metadata except what must change to reflect new raw payload size/wrapping

## Future expansion order

### Phase 2
- build field planners and capability profiles on top of the now-confirmed SNES map and `.dsv` wrapper model
- verify roster ID ordering
- verify name-buffer padding behavior
- expand the read-only DS research CLI only where it materially improves fixture validation

### Phase 3
- inventory/equipment crosswalk
- selected stat mapping

### Phase 4
- location/timer/story mapping
- DS-only progression compatibility rules

## Suggested controlled-fixture tasks

### Party verification
Create one DS save per possible active-party member in slot 1, diff the target byte, and confirm roster ordering.
Current evidence:
- one real-save pair corroborates `0 = Crono`, `2 = Lucca`, and `4 = Frog`
- that pair also changed save count, unknown slot-local bytes near `0x0D4C`, `0x0D5C`, `0x0D70`, `0x21E8`, and tail bytes, so it is not sufficient to close CT-009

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
- party mapping before fixture verification: `blocked`
- inventory crosswalk entries with multiple plausible targets: `ambiguous`

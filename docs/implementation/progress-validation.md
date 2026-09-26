# Progress Validation

CT-012 has confirmed save layouts and a narrow Cathedral checkpoint experiment,
but production conversion still preserves story, location, and party availability.
Read-side confidence, local experiments, and shipping write ownership are separate.

## Current evidence

- [Location ROM trace](../../data/location_static_evidence.json): exact US ROM,
  ARM9, and overlay hashes; save/load instructions and field consumers.
- [Story and roster trace](../../data/story_roster_static_evidence.json): nine
  roster entries, joined-character mask, and shared chapter-counter evidence.
- [Cathedral event trace](../../data/cathedral_checkpoint_evidence.json): native
  before/after pairs and the distinction between persistent event state and
  battle-result scratch.
- [Checkpoint runtime experiment](cathedral-checkpoint-validation.md): reverse
  recruitment experiment against the original pre-event SNES template.
- [Earlier gameplay round trip](converted-gameplay-validation.md): character,
  tech, battle, and save/reload evidence with its separate fixture limitations.

## Confirmed layouts and shipping ownership

All offsets are slot-local. Confirmed layouts do not authorize arbitrary writes.

| Field | SNES | DS | Current ownership |
|---|---|---|---|
| Timer | `0x5E3`, clock counters | `0xD4C`, u32 seconds; mirror `0x21E8` | Written in both directions |
| Current map | `0x5F3`, u16 | `0x428`, u16 | Read; preserve target on conversion |
| Starting X/Y | `0x5F5/0x5F6`, u8 each | `0x42A/0x42B`, u8 each | Read; preserve target on conversion |
| Starting facing | `0x5F7` | `0x42C` candidate | Preserve target |
| Story counter | `0x603` | `0x228` | Confirmed research mapping; no production write |
| Full roster | `0x580..0x588` | `0xD38..0xD40` | Only same-member active-party reordering is written |
| Joined characters | `0x5AF`, upper seven bits | `0xD41`, upper seven bits | Preserve target |

The first event-buffer byte is a shared story counter, corroborated by save-menu
chapter consumers and native Cathedral progression. It is not a complete story
signature. The 512-byte event buffers also contain platform differences and
scratch data; copying them wholesale is unsafe.

SNES map `0x1F1` selects an overworld descriptor. The observed Cathedral checkpoint
is on the 600 AD overworld outside the building, not the Cathedral interior.
The SNES overworld loader multiplies saved X/Y by eight to obtain pixel positions.
The DS serializer independently stores map, X, and Y. Its secondary location
triples at `0x42E..0x432` and `0x434..0x438` load into separate live fields; they
are not proven mirrors that should be synchronized automatically.

## Correction to the old era hypothesis

The historically named `era_indicator_candidate` at DS `0x204A` is **one byte**.
ARM9 copies it separately from `0x204B`; overlay code independently reads and
sets its corresponding byte. Inspection now reads u8, with a regression proving
that a nonzero adjacent byte cannot inflate the candidate value.

Its meaning as an era remains unconfirmed. Earlier corpus associations between
values 2, 3, and 5 and particular locations were correlations, not a complete era
crosswalk. The static trace leaves overworld/action-state semantics plausible.
Do not use this candidate to select or write an era. The existing report key is
retained for compatibility; both bytes remain unowned.

## Cathedral checkpoint boundary

In the independently played SNES and DS recruitment pairs, the event buffers
changed at exactly two relative offsets: `0x000` (`0x12 → 0x15`) and `0x1EE`
(`0x51 → 0x0F`). The SNES battle cleanup routine rebuilds `0x1EE` from enemy
results. That byte is battle scratch, not an additional recruitment flag.

The organ passage uses a separate persistent flag, relative `0x0FF`, mask `0x10`.
The SNES scene sets it when the organ is used and reads it when rebuilding the
passage. It stays clear at the tested post-recruitment, pre-organ checkpoint.
DS flag equivalence requires its own evidence before this bit can transfer.

Full roster, joined state, character/tech state, and names must remain coherent
with the counter. An isolated chapter-counter write is not a supported migration.
Seven unchanged cross-platform event-buffer differences also remain preserved.

## Next promotion gates

1. Trace the DS recruitment and organ consumers, including the corresponding
   persistent flag and any platform-specific scene state.
2. Define a narrowly recognized checkpoint with explicit source/target guards;
   reject incompatible story, map, roster, or character state.
3. Validate both directions against pre-event templates: load, re-enter the
   scene, continue an event and battle, save normally, and reload a fresh process.
4. Only then give a planner and capability profile ownership of those specific
   fields and masks. Keep other story bits, return-location tuples, vehicle state,
   and DS-only features preserved.

The [controlled-fixture method](progress-map-vs-story-controlled-fixture.md)
remains useful for later locations. The older public archive was insufficient to
isolate these meanings; the controlled native pairs and ROM traces supersede the
previous recommendation to rely solely on progression-band template selection.

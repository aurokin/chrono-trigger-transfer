> Historical record: `cathedral_experimental`, `rescue_experimental` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Progress Validation

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

CT-012 has confirmed save layouts and bounded Cathedral and rescue checkpoint
profiles for recorded save families. Since October 17, 2026 the default campaign
profiles carry story, location and party availability from the source; the
`*.default` profiles preserve the template's ([campaign story](../overview/mapping-matrix.md#experimental-campaign-story)).
Read-side confidence, bounded runtime evidence, and general write ownership are separate.

## Current evidence

- [Location ROM trace](../../data/location_static_evidence.json): exact US ROM,
  ARM9, and overlay hashes; save/load instructions and field consumers.
- [DS Sanctuary scene trace](../../data/ds_cathedral_scene_evidence.json):
  independent resource loading, opcode dispatch, chapter/joined updates, and organ bit.
- [Story and roster trace](../../data/story_roster_static_evidence.json): nine
  roster entries, joined-character mask, and shared chapter-counter evidence.
- [Cathedral event trace](../../data/cathedral_checkpoint_evidence.json): native
  before/after pairs and the distinction between persistent event state and
  battle-result scratch.
- [Checkpoint runtime experiment](cathedral-checkpoint-validation.md): guarded
  SNES → DS → SNES continuation using original pre-event templates.
- [Rescue checkpoint acceptance](rescue-progression-evidence.md): guarded
  post-farewell transport, Marle recovery and Cathedral revisits.
- [Fair-history evidence](fair-history-validation.md): separate bounded cat/candy
  and Silver Points capabilities; household state remains preserved.
- [Earlier gameplay round trip](converted-gameplay-validation.md): character,
  tech, battle, and save/reload evidence with its separate fixture limitations.

## Confirmed layouts and shipping ownership

All offsets are slot-local. Confirmed layouts do not authorize arbitrary writes.

| Field | SNES | DS | Current ownership |
|---|---|---|---|
| Timer | `0x5E3`, clock counters | `0xD4C`, u32 seconds; mirror `0x21E8` | Written in both directions |
| Current map | `0x5F3`, u16 | `0x428`, u16 | Read; preserve target on conversion |
| Starting X/Y | `0x5F5/0x5F6`, u8 each | `0x42A/0x42B`, u8 each | Experimental profile writes tested same-map X/Y; defaults preserve |
| Starting facing | `0x5F7` | `0x42C` candidate | Preserve target |
| Story counter | `0x603` | `0x228` | Cathedral/rescue profiles write their recorded stage; defaults preserve |
| Full roster | `0x580..0x588` | `0xD38..0xD40` | Defaults reorder the same active members; experimental profile writes recorded nine-entry roster |
| Joined characters | `0x5AF`, upper seven bits | `0xD41`, upper seven bits | Experimental profile writes recorded mask; defaults preserve |
| Organ flag | `0x702`, bit `0x10` | `0x327`, bit `0x10` | Experimental profile transports recorded open/closed state; defaults preserve |

In this table "defaults" means the `*.default` profiles. The campaign profiles, the
defaults since October 17, 2026, carry all three location tuples, the event buffer
(story counter and organ flag included), the roster and the joined mask.

The first event-buffer byte is a shared story counter, corroborated by save-menu
chapter consumers and native Cathedral progression. It is not a complete story
signature. The 512-byte event buffers also contain platform differences and
scratch data, so the campaign profiles carry the buffer except its excluded and
DS-only bits.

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
It is not used to select an era. The campaign profiles write it as a save-mode
byte (`5` world, `3` field, `2` End of Time). The existing report key is retained
for compatibility.

## Cathedral checkpoint boundary

In the independently played SNES and DS recruitment pairs, the event buffers
changed at exactly two relative offsets: `0x000` (`0x12 → 0x15`) and `0x1EE`
(`0x51 → 0x0F`). The SNES battle cleanup routine rebuilds `0x1EE` from enemy
results. That byte is battle scratch, not an additional recruitment flag.

The organ passage uses a separate persistent flag, relative `0x0FF`, mask `0x10`.
The SNES scene sets it when the organ is used and reads it when rebuilding the
passage. It stays clear at the tested post-recruitment, pre-organ checkpoint.
The DS resource and interpreter independently confirm the same flag. A DS
organ-only game save changes exactly this one event byte, matching read-only RAM.

Full roster, joined state, character/tech state, and names must remain coherent
with the counter. An isolated chapter-counter write is not a supported migration.
Those early pairs retained seven cross-platform event-buffer differences; later
pickup audits established the three additional owned flags described below.

## Experimental checkpoint ownership

The `cathedral_experimental` profiles in both directions own the counter,
organ bit, three audited source pickup flags, nine roster entries, joined mask,
and tested same-map X/Y only for recognized checkpoint families. References
distinguish independently played sources from accepted converted descendants.
The separate `rescue_experimental` profiles also couple their recorded farewell,
Hall, conveyor and puzzle state; their exact ownership is in the
[rescue report](rescue-progression-evidence.md#independent-ds-checkpoint-and-admission).
Fingerprints bind the complete selected
slot after masking documented variable player fields, the DS checksum, and battle
scratch, SNES saved RNG, and validated ordinary bag entries. Ordered SNES key
state, the DS key array, unowned tech bits, unknown character bytes, secondary location
tuples, and all other event/opaque state remain signature-bound. Each platform
has its own reference; the seven cross-platform differences are not wildcarded.

A guard failure adds an error, preventing the writer from producing even a partial
ordinary conversion. Complete names, all confirmed character fields, equipment,
coupled tech writes, gold, save count, and source-exact ordinary inventory writes
are required. Recognition uses only explicitly named stages; a new stage cannot
qualify by sharing an existing reference-name prefix.
The additional played SNES return family retains its exact secondary-location
state; unrelated coordinates are not wildcarded. Unmatched and organ-open states outside
the explicitly recorded families are rejected. See the
[checkpoint model](../../data/cathedral_checkpoint_model.json) and
[runtime validation](cathedral-checkpoint-validation.md).

The campaign profiles (M4, October 17, 2026) now carry general story and location
state; they carry the Epoch block since M11.

The [controlled-fixture method](progress-map-vs-story-controlled-fixture.md)
is kept as history. The older public archive was insufficient to
isolate these meanings; the controlled native pairs and ROM traces supersede the
previous recommendation to rely solely on progression-band template selection.

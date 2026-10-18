# Canonical IR

`ChronoTriggerIr` is the direction-neutral representation emitted by the SNES and
DS adapters. Planners compare source and destination IRs to decide which writes
are allowed. A decoded field is not permission to write it.

The authoritative definitions are:

- [Python IR types](../../src/saveconv/games/chrono_trigger/ir.py): `ChronoTriggerIr`,
  `CharacterCanonical` and the serialized `TypedDict` shapes.
- [IR JSON schema](../../schemas/chrono-trigger-ir.schema.json): serialized contract.
- [Core protocols](../../src/saveconv/core/contracts.py): adapter, planner, writer
  and direction boundaries.
- [Mapping matrix](../overview/mapping-matrix.md): current read/write ownership.

## Sections and responsibilities

| Section | Current purpose |
|---|---|
| `meta` | Game, source format/slot, parser version, checksum result and parser warnings. Internal slots are zero-based; CLI slots are one-based. |
| `canonical` | Names, resources, normalized active party, characters, inventory, progress and optional tech state. |
| `native.source` | Adapter-specific facts, byte offsets and checksum values used for provenance and guarded planning. |
| `native.target_templates` | Reserved shape; current adapters emit an empty object. The destination is parsed into a separate IR. |
| `confidence` | Path-based `confirmed`, `provisional` or `unknown` labels. Planners check the specific fields they require. |
| `opaque` | Notes and unknown-region metadata; current adapters initialize empty collections. This is not a copy of every unowned byte. |

The original destination bytes remain the writer's input. Preserving unknown
bytes does not depend on serializing them into the IR: only explicit owned
writes and the selected checksum alter that original buffer.

Unknown values can be null or absent according to their field schema.
`CharacterCanonical.to_dict()` omits unavailable scalar character fields rather
than inventing zeros. A parent group's provisional/unknown label does not erase
confirmed child fields, and a confirmed read mapping alone does not grant cross-
format write ownership.

## Semantics that affect conversion

### Characters and techs

- `max_hp` is the effective maximum including equipment; `base_max_hp` is the
  growth input before equipment effects.
- `next_level_exp` is remaining EXP to the next level, not an absolute threshold.
- `stats.baseline_*` preserves growth inputs separately from base/current stats.
- `total_tp` and `next_tech_tp` are character fields; the latter is remaining TP
  to the next tech.
- `canonical.techs` contains seven counts, seven single masks, fifteen dual masks,
  fifteen triple masks and a magic-access mask. Parsed masks can contain native
  opaque bits. Planners merge only confirmed shared bits into destination masks.

Tech state and all seven characters' TP transfer as one guarded unit under
character ownership. This requires valid, confirmed source/target state and
representable loadouts. See [character validation](../implementation/character-fidelity-validation.md)
for evidence and [reverse representability](../implementation/reverse-representability.md)
for rejection behavior.

### Party

`canonical.party.active` lists decoded active members; it is not a raw
three-byte roster and need not have three entries. Native roster positions and
inactive identities remain available separately. The `*.default` profiles can
reorder only the same unique active members; recruitment, reserve membership and
story availability stay with the template there. The campaign profiles (the
defaults) write the source's roster and joined mask with its story.

### Inventory and progress

Current adapters populate `inventory.native_items` and leave `canonical_items`
empty. `mapping_ready` and planner validation are distinct from a universal
portable item list: shared-ID mapping, key preservation, category checks and
count policy happen during planning. The [inventory contract](../implementation/inventory-merge-design.md)
is authoritative for these rules.

Both adapters expose decoded timer, map and position where supported.
`progress.story_state` remains null; the campaign planner reads the event
buffer, locations, roster and keys straight from the slot
([story state](../../src/saveconv/games/chrono_trigger/story_state.py)), and bounded
checkpoint fingerprints and event facts live in adapter-specific native metadata.
Silver Points and Cat Food are readable resources; the campaign profiles carry
them with the event buffer, and the `*.default` profiles preserve their
destination values.
Use the mapping matrix for explicit profile exceptions.

## Planning and writing contract

A field planner receives source and target representations, slot indices, a
capability profile and mismatch policy through `FieldPlanner.build_plan(...)`.
It returns a `ConversionPlan` contribution. Direction orchestration merges
contributions and resolves decisions before a writer applies them.

The actual writer protocol is:

```python
apply_plan(self, raw_bytes: bytes, plan: ConversionPlan) -> bytes
```

The target slot is in `plan.meta`; the writer does not receive source IR or
choose mappings. Writers validate the plan and destination, apply only explicit
writes, and refresh the selected checksum. See the
[conversion plan schema](../../schemas/conversion-plan.schema.json) and
[conceptual flow](../appendices/pseudocode.md).

Conversion choices, losses, preservation reasons and unresolved decisions belong
in the plan/report, not in mutated parsed IR. Restoration sidecars carry only
bound lost values for owned fields; they never give a field new meaning. Extending confirmed
ownership therefore requires planner/profile evidence and tests, rather than
silently broadening the meaning of a decoded field.

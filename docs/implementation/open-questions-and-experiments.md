# Open Questions and Experiments

This is the technical question catalog. The [roadmap](../overview/roadmap.md)
sets work order; [project status](../overview/project-status.md) summarizes
progress. Use the [mapping matrix](../overview/mapping-matrix.md) for current
write ownership and [controlled research methods](reverse-engineering-plan.md)
for experiment design.

## Open fidelity questions

| Question | What is established | What still needs evidence |
|---|---|---|
| How broadly do character and tech behaviors survive transport? | Corrected character/tech mappings; bounded native, direct and actual-return gameplay | Remaining character behavior families, characters, equipment effects and progression stages; see the [behavior matrix](../../data/character_behavior_matrix.json) |
| Can story progress travel without substituting template history? | Fingerprint-bound Cathedral and rescue checkpoints, selected pickup/event mappings, and fair-history continuations | Later chapters, keys and optional histories, repeated switching through the ending; see the [campaign plan](../../plans/archive/campaign-transport.md) |
| Do fair resources and household history remain coherent? | Bounded cat/candy history and Silver Points profiles, native food-cap controls and recorded converted routes | Remaining actual cat/candy return order, paired household population behavior, count limits and ending consumers; see [fair-history validation](fair-history-validation.md) |
| Which location state is required for general transport? | Primary map and X/Y save/load bindings; tested same-map writes in checkpoint profiles | General era/vehicle/spawn/return-location semantics and secondary location tuples; see [progress validation](progress-validation.md) |
| What does DS `0x204A` mean? | Independently serialized one-byte field | Era semantics remain unconfirmed; do not use it as an era selector |
| What do adjacent DS metadata and late unlock regions mean? | Specific archive patterns, RAM anchors and overlay consumers | `0x0D5C`, `0x0D70`, secondary/tail metadata, late `0x2056..0x20D2` and `0x2110` save semantics; preserve unless separately owned |
| How broad is name support? | Current visible payload codecs and observed blank-name dialogue fixes | Native DS naming-menu termination/tail rules and broader renderer/encoding cases; see [name-codec validation](name-codec-validation.md) |
| Which other game revisions are compatible? | Evidence binds the recorded ROMs, save families and emulator cores | Regional/revision equivalence requires separate validation; matching offsets alone is insufficient |

The [early-party block](early-party-runtime-validation.md) and
[permanent-strength block](character-boost-validation.md) close their declared
scenarios, not all character behavior. In particular, permanent strength at low
stats does not certify other boost items, accessory effects or caps.

## Discovery questions already answered

These should not reappear as first-priority offset hunts:

- **Shared item IDs:** the crosswalk and ordinary-inventory writers exist in
  both directions. DS entries are `u16 id + u8 count + one opaque byte`.
  Shared mapping does not make DS-exclusive items representable on SNES (they
  are left out and sidecar-restored) or grant ordinary profiles ownership of key
  progression. See the
  [inventory contract](inventory-merge-design.md).
- **Character status:** HP/MP, level, EXP, next-level distance, growth baselines
  and combat fields are mapped. The old status/MP/EXP archive interpretations
  are superseded by [runtime corrections](runtime-mapping-corrections.md) and
  [character validation](character-fidelity-validation.md).
- **Techs:** learned masks, counts, TP and magic access transfer as a guarded
  unit. Later technique behavior still needs broader gameplay evidence.
- **Timer:** DS `0x0D4C` and mirror `0x21E8` store seconds and are written
  together. They are inside the selected slot, not examples of unknown
  file-tail metadata.
- **Party IDs and joined mask:** active IDs `0x00..0x06` and inactive identities
  `0x80..0x86` are verified; `0x80` is not an interchangeable empty marker.
  DS `0x0D41` upper seven bits encode joined characters; narrow
  checkpoint profiles own the recorded masks. The low bit remains preserved.

## Choose a controlled experiment

Start with the missing observable behavior, then select the smallest experiment
that distinguishes competing explanations. Reuse the
[character behavior matrix](../../data/character_behavior_matrix.json) and
existing protocols instead of inventing another parallel checklist.

For location/story work, use the
[map-versus-story fixture design](progress-map-vs-story-controlled-fixture.md).
Separate adjacent-map movement from a specific event trigger. Compare native
SNES and DS setters and consumers before proposing a checkpoint write.

For unknown party-adjacent metadata, change party order in the same slot while
holding map, inventory and story stable. Explain timer and save-count changes
before assigning meaning to nearby bytes.

For DS name tails, use short, full-capacity and shortened names. Compare the
whole 16-byte stride and observe dialogue as well as menu display; exact reload
bytes alone previously missed blank-name failures.

Archive entropy, clustering and cross-version similarity can narrow candidates.
They cannot promote semantics or establish faithful gameplay. Steam and
late-unlock investigations are [deferred research](../research/README.md), not
dependencies for the next character experiment.

## Save comparison workflow

Keep raw fixtures and generated reports under ignored `local-data/` with exact
actions, ROM/core identity, slot, hashes and visible expected values. Pair
before/after saves from the same slot and explain unrelated changes as possible
contamination. Do not claim a single-variable pair when ordinary gameplay also
changes rewards, timer, party or story state.

```bash
uv run ct-convert inspect-ds-raw path/to/before.sav
uv run ct-convert snapshot-ds-raw path/to/before.sav
uv run ct-convert compare-ds-raw path/to/before.sav path/to/after.sav
```

Record matching manifest `experiment` metadata for tracked pairs: shared
`family`, paired `before`/`after` roles and narrow `focus_domains`. Preserve
useful inspection and comparison JSON beside the raw inputs.

The JSON `exploration` section contains heuristics. Slot-state labels,
experiment-cleanliness assessments, change profiles and watch-window hits help
triage; they do not prove save semantics. Confirmed character fields, including
EXP, are decoded separately. The historically named era candidate remains
exploratory.

New write ownership requires independent semantic evidence, focused preservation
and behavior checks, explicit planner/profile ownership, and documented limits.
Read-side decoding can precede ownership. Follow the full
[promotion gate](reverse-engineering-plan.md#promotion-gate).

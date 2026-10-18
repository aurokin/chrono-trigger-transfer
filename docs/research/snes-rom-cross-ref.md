# SNES ROM Cross-Reference Evidence

The original research proposal assumed several SNES fields were copied directly
to DS and described `0x5E6` as hours. Those claims were not established by the
proposal. The clock is six counters at `0x5E3..0x5E8`, followed by an overflow
flag at `0x5E9`; see the [SNES format reference](../reference/file-format-snes.md).
Do not use the former proposal as a mapping contract.

## Confirmed findings

The local US ROM disassembly now provides concrete source-side evidence:

| Subject | SNES evidence | Current record |
|---|---|---|
| Inventory excludes equipped copies | `C2:9CC1..C2:9CD9` adds old equipment to the bag and removes new equipment; bank FF saves RAM `0x2400/0x2500` into slot `0x000/0x100` | [Inventory contract](../implementation/inventory-merge-design.md) |
| Base and effective max HP differ | Character `+0x05` is base HP; `+0x3F` is effective HP. The healing path at `C2:8E82` clamps current HP against `+0x3F`; `C2:8D1C` applies earring multipliers | [Character validation](../implementation/character-fidelity-validation.md) |
| Growth and battle state | Level, EXP, next-level distance, growth baselines, and current stats have source-side code bindings and independent DS runtime/static corroboration | [Static evidence manifest](../../data/character_runtime_static_evidence.json) |

Confirmed character semantics do not establish shared story or location
semantics. The current [mapping matrix](../overview/mapping-matrix.md) states
what the converter owns.

## Retained progression leads

These remain research leads, not writable mappings:

- SNES slot `0x5F3` and DS `0x0428` have current-map serializer/loader
  evidence. The campaign profiles (the defaults) now carry the location tuples
  of world and save-point saves and the Epoch block with the story; the
  `*.default` profiles preserve the destination map.
- DS `0x204A` had archive values `2`, `3`, and `5` and was proposed as an era
  candidate. Neither those values nor similarly labeled SNES locations prove
  that interpretation.
- Archive hotspots `0x10AF..0x1163`, `0x13FB..0x15E2`, `0x1818..0x18AB`, and
  `0x204A..0x2138` were proposed for story-state comparison. Correlated save
  differences do not identify individual event flags or a shared byte layout.

Use [progress validation](../implementation/progress-validation.md) and the
[controlled research methods](../implementation/reverse-engineering-plan.md)
for the current evidence boundary. Active work belongs to the
[roadmap](../overview/roadmap.md), not a second
phase plan in this note.

## Local source material

The ignored local inputs are the US ROM under
`local-data/roms/chrono-trigger/snes/`, the disassembly under
`local-data/references/dscotton-ct-disassembly/`, and the mcred and EpochEditor
checkouts under `local-data/references/`. Paths describe local evidence and are
not portable dependencies. Keep ROMs, disassembly payloads, and derived binary
dumps out of version control; commit only curated findings and provenance.

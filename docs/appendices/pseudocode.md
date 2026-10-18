# Conversion Flow and Implementation Pointers

This appendix explains the control flow. Executable byte layouts, checksum
routines and wrapper parsing live in the linked source; they are not duplicated
here as a second implementation. Start with the
[operator guide](../implementation/operator-guide.md) to run a conversion, or
[canonical IR](../reference/canonical-ir.md) for the data contracts.

## Template-first flow

```text
source save + selected slot       destination template + selected slot
             │                                  │
             └──── parse and validate inputs ────┘
                              │
                source IR + destination IR
                              │
          field planners + capability profile + mismatch policy
                              │
               merge plan and resolve decisions
                              │
          ┌───────────────────┴────────────────────┐
       dry run                                  real write
    plan + report                 validate and apply explicit writes
                                                  │
                                   refresh selected slot checksum
                                                  │
                                preserve/rebuild wrapper if requested
                                                  │
                                   output bytes + conversion report
```

The CLI protects input/output paths and stages artifact writes after conversion.
A planner can decode more than its profile permits it to write. Error-level
issues or unresolved decisions prevent writer application; a successful write
still does not prove gameplay continuation. The campaign profiles (the defaults)
carry the source's story and location; the `*.default` profiles leave both with
the destination template.

## Source of truth by operation

| Operation | Implementation |
|---|---|
| Direction-neutral IR | [`ChronoTriggerIr`](../../src/saveconv/games/chrono_trigger/ir.py) |
| Forward orchestration | [`SnesToDsDirection.execute_conversion`](../../src/saveconv/games/chrono_trigger/directions/snes_to_ds.py) |
| Reverse orchestration | [`DsToSnesDirection`](../../src/saveconv/games/chrono_trigger/directions/ds_to_snes.py) |
| Profile ownership | [`CapabilityProfile`](../../src/saveconv/core/policies/capability_profiles.py) |
| Plan composition | [`merge_plans`](../../src/saveconv/core/plans/merge.py) |
| Decision resolution | [`resolve_conversion_plan`](../../src/saveconv/core/plans/resolve.py) |
| DS slot patching | [`DsSlotWriter.apply_plan`](../../src/saveconv/games/chrono_trigger/writers/ds_slot_writer.py) |
| SNES slot patching | [`SnesSlotWriter.apply_plan`](../../src/saveconv/games/chrono_trigger/writers/snes_slot_writer.py) |
| CLI path protection and staged output | [`cli.py`](../../src/saveconv/cli.py) |

## Checksums and addressing

[SNES adapter](../../src/saveconv/games/chrono_trigger/adapters/snes.py)
`compute_slot_checksum` implements the folded 16-bit word checksum. The writer
uses `write_snes_slot_checksum` for the selected slot; it does not recompute or
repair the other slots. All SNES template slots must already be checksum-valid.

[DS adapter](../../src/saveconv/games/chrono_trigger/adapters/ds.py)
`compute_slot_checksum` sums bytes after the slot's four-byte checksum field.
`write_ds_slot_checksum` refreshes only the selected slot. `ds_abs` converts a
validated zero-based slot index and local offset to a file offset. Use the
[SNES format reference](../reference/file-format-snes.md) and
[DS format reference](../reference/file-format-ds.md) for layout details.

These routines establish container consistency, not semantic equivalence or
successful game loading.

## DeSmuME wrappers

[`DsDsvAdapter`](../../src/saveconv/games/chrono_trigger/adapters/ds_dsv.py) parses
the terminal footer and preserves wrapper metadata/extra bytes when rewrapping.
`classify_dsv_candidate` distinguishes valid wrappers, raw false positives and
ambiguous candidates; forward direction orchestration handles the explicit
`--template-raw` / `--template-dsv` hints. A recognizable malformed wrapper must
not silently become raw data. Searching for a cookie anywhere in a buffer and
slicing at a guessed offset is insufficient.

Changing the output container is separate from changing save-slot ownership.
The raw slot writer works on normalized destination bytes; wrapper handling
surrounds that step. Runtime acceptance remains a separate
[save/reload validation](../implementation/runtime-reload-validation.md).

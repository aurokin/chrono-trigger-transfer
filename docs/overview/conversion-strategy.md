# Conversion strategy

[Current status](project-status.md) · [Exact field ownership](mapping-matrix.md) · [Operator guide](../implementation/operator-guide.md)

Both directions parse a source save and patch one selected slot in a known-good
destination template. The template supplies state the converter does not own.
This preserves opaque/native data while confirmed mappings gradually expand.
It also means a successful conversion is not automatically a faithful playthrough.

## Inputs and outputs

SNES uses raw SRAM (`.srm` or raw `.sav`). Forward DS templates accept raw
cartridge saves or a DeSmuME `.dsv` wrapper; reverse DS input requires raw bytes.
Emulator savestates are not conversion inputs. The CLI
numbers source and destination slots **1–3**; internal indices are **0–2**.
The DS output normally matches the template wrapper, with explicit raw/DSV
selection available. Both directions require a destination template.

## Pipeline

```mermaid
flowchart LR
    S[Source save] --> A[Parse and decode IR]
    T[Destination template] --> V[Validate native state]
    A --> P[Build field-group plans]
    V --> P
    C[Profile and mismatch policy] --> P
    P --> R[Resolve decisions and report]
    R --> D{Executable?}
    D -->|No| X[Report rejection or pending decisions]
    D -->|Yes| W[Apply explicit writes to one slot]
    W --> K[Recompute selected checksum]
    K --> O[Preserve wrapper and publish output]
```

A dry run stops before writing. The preview and execution use the same planning
rules; unresolved decisions or error-level guards must not become partial output.
The [implementation contracts](../implementation/implementation-plan.md) identify
the responsible modules.

## Ownership and policy are separate

A capability profile selects the permitted write surface. A mismatch policy
controls how representability problems and ambiguities are handled within it.
Neither a permissive policy nor a sidecar gives an unconfirmed field meaning.

| Choice | Effect |
|---|---|
| `campaign` profiles (the defaults) | The source's whole story state (events, location, party availability, keys, Epoch) with its player state; DS-only bytes derived, template-owned or sidecar-restored |
| `default` profiles | Confirmed characters, guarded tech state, ordinary inventory and time, with direction-specific policies; story stays with the template |
| Forward `safe_v1` | Narrow names/resources/party profile |
| `source_inventory` profiles | Exact shared ordinary bag counts; reject uncertain raw inventory; retain template keys |
| Experimental profiles | Only recorded Cathedral/rescue, cat/candy, Silver Points or household families, under coupled guards |

Default forward inventory merges, retaining destination items absent from the
source. Default reverse inventory replaces shared ordinary counts and preserves
template keys/opaque IDs. Equipment is separate from bag quantities; do not
subtract equipped copies. See the [inventory contract](../implementation/inventory-merge-design.md).

Under the `default` profiles, party writes reorder the same unique active members
at their native positions, preserving inactive identities, and membership, story and
location stay with the target. The campaign profiles carry them from the source. The
[mapping matrix](mapping-matrix.md) defines each profile's exact surface; for the
experimental profiles, matching a map or counter is insufficient.

## Mismatches and reports

The [mismatch policy](../implementation/mismatch-policy.md) defines `exact`,
`derived`, `defaulted`, `preserve_target`, `lossy`, `ambiguous` and `blocked`.
The default policy is `compatible`; strict/loss options can reject a conversion
that a compatible preview would otherwise permit.

Read `outcome_summary` first: transferred, preserved and blocked groups,
continuation posture, and unresolved decisions. Detailed arrays explain each
write, loss and assumption. A report saying the template is compatible does not
certify that a battle, story event or subsequent save was tested.

Names transfer only when representable; otherwise the individual target name
stays and the loss is reported. Reverse conversion reports DS-only losses and
range reductions. A real write also stores lost names, gold, save count and
time in a restoration sidecar beside the output. A later return trip uses it
only if the source's play time, save count and EXP have not fallen below the
exported values, restores each value only into a write it already plans, and
only while the returning save still holds the exported value; a value changed
in play wins. DS-only items left out or unequipped on SNES return the same way;
other state remains lost. See the [operator guide](../implementation/operator-guide.md#restoration-sidecars)
and [reverse representability](../implementation/reverse-representability.md).

## Preservation and validation

Writers preserve every byte outside their plan and the selected checksum,
including other slots, DS headers/tails and unknown name-stride bytes. The DS
and SNES writers require a valid checksum in the selected slot only; empty or
invalid other slots stay byte-identical. Do not silently repair or replace inputs.

Tests and offline fixtures establish declared writes and preservation. Static
traces establish byte meanings. The paired differential and load smoke check
conversions against native saves across the corpus. Native controls and converted
gameplay establish the played scenario. Promotion to broader ownership needs the
corresponding [evidence](../implementation/evidence-guide.md), including actual
game-written return legs when claiming repeated transport.

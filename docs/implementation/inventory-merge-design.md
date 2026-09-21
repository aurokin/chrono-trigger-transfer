# Inventory Merge Contract

The default SNES → DS profile owns the five ordinary DS inventory category arrays
when source and template inventories decode cleanly. The key-item array remains
byte-identical to the template, matching its preserved story state. The conservative `safe_v1`
profile preserves inventory. Reverse inventory uses a separate implemented policy: shared ordinary source
items replace template ordinary items, while template key items and opaque IDs
remain. See [reverse representability](reverse-representability.md).

## Source counts and equipment

SNES inventory already excludes equipped copies. Its equipment-change routine
adds the old item to inventory and removes the newly equipped item. The local
US disassembly identifies this at ROM `C2:9CC1..C2:9CD9` (`bank_C2.asm`), and
the save table in `bank_FF.asm` copies the RAM inventory arrays at `0x2400/0x2500`
to slot offsets `0x000/0x100`.

Therefore normalization crosswalks and sums source bag quantities directly.
**Do not subtract equipped copies again.** The earlier merge design and code
made that incorrect assumption, losing spare copies when the same item was
equipped. Character equipment is mapped separately by the character planner.

The reference checkout is local evidence under ignored `local-data/`; no ROM
or disassembly payload belongs in the committed tree. See
[runtime mapping corrections](runtime-mapping-corrections.md) for related
source-equipment corrections.

## Implemented merge behavior

The [crosswalk](../../src/saveconv/games/chrono_trigger/crosswalk.py) maps SNES
IDs to category-prefixed DS IDs. The
[merge helper](../../src/saveconv/games/chrono_trigger/inventory_merge.py)
operates on counts and ordered entries; the
[inventory planner](../../src/saveconv/games/chrono_trigger/planners/inventory.py)
encodes explicit writes. Writers do not decide merge policy.

For each ordinary category:

1. Ignore empty source entries, translate supported IDs, and accumulate bag
   quantities. Report unmapped and dummy source IDs.
2. Walk template entries in their existing order. Preserve DS-only/unmapped
   entries, shared IDs duplicated in the template, and shared items absent
   from the source; report each preservation reason.
3. For an unambiguous shared item present in the source, replace its quantity
   with the source quantity.
4. Append new source items in ID order until the category is full. Report every
   dropped entry; preserve existing template order.
5. Encode counts within the supported range, report clamping, and zero-fill
   unused array capacity. Leave bytes outside planned arrays untouched.

Key items use a separate preservation policy in both directions. Source key
items are not imported, even when the target has no matching entry. The forward
planner emits no writes to the key-item array, retaining its exact order,
duplicates, counts, and unused bytes. It reports each differing source key
quantity as a loss with the retained template quantity; matching quantities
need no loss. The report also identifies template key-item preservation.

DS entries are `u16le id + u8 count + one opaque byte`. Counts are capped at
99; the writer leaves each entry's opaque fourth byte unchanged, including when
clearing an unused entry. Category boundaries and capacities are
recorded in the [DS format reference](../reference/file-format-ds.md).

## Fidelity limit

This is a preservation-oriented merge, not source-faithful inventory transfer.
It keeps template ordinary items absent from the source, including shared equipment.
Template key items and DS-only items are also retained. The result can contain extra items
and progression prerequisites that the source player did not own.

A future source-faithful policy needs explicit handling for absent shared items,
DS-only state, duplicate template IDs, key-item/event coupling, and capacity
loss. Define and test those choices before changing the current policy. Never
infer a story flag from possession of a key item alone.

## Required regression behavior

- An equipped item does not reduce a spare copy already present in the source bag.
- Shared source quantities replace unambiguous matching template quantities.
- New source items append deterministically; capacity loss is explicit.
- DS-only, absent-source, and duplicate-template cases remain visible in reports.
- Count clamping and unsupported IDs produce losses rather than silent changes.
- Source-only key items are not inserted; the entire template key-item array stays unchanged.
- Only explicit inventory writes and the selected checksum change.

These tests establish merge behavior; gameplay and story consequences need
controlled in-game evidence under the [implementation plan](implementation-plan.md).

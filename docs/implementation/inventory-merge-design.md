> Historical record: `chrono_trigger.ds.source_inventory`, `chrono_trigger.snes.source_inventory` was retired on November 15, 2026; the campaign profiles supersede it.

# Inventory Transport Contract

The `ds.default` SNES → DS profile owns the five ordinary DS inventory category arrays
when source and template inventories decode cleanly. The key-item array remains
byte-identical to the template, matching its preserved story state. The campaign
profiles (the defaults) build on the source-exact profiles below and also rewrite key
items from the source ([mapping matrix](../overview/mapping-matrix.md#experimental-campaign-story)). The conservative `safe_v1`
profile preserves inventory. Reverse inventory uses a separate implemented policy: shared ordinary source
items replace template ordinary items, while template key items and opaque IDs
remain. See [reverse representability](reverse-representability.md).

## Confirmed item boundaries

The shared consumable range is SNES `0xBD..0xCF` → DS `0x4001..0x4013`.
The shared key range is SNES `0xD0..0xE7` → DS `0x5001..0x5018`.
Petal, Fang, Horn, Feather, and Seed are key-category items on DS. Pendant is
SNES `0xD6` → DS `0x5007`. The former sequential key rule started five IDs too
late and also misclassified those barter materials as consumables. The corrected
crosswalk applies to every profile, including defaults.

The US DS executable converts legacy IDs at `0x02040238`; both ROM name tables
independently corroborate the boundary. See the hashes, all 43 consumable/key
mappings, and qualifications in
[inventory evidence](../../data/inventory_transport_evidence.json).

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

## Default forward merge behavior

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

## Source-exact ordinary inventory

The opt-in `chrono_trigger.ds.source_inventory` and
`chrono_trigger.snes.source_inventory` profiles replace ordinary inventory with
exact shared source bag counts. Both Cathedral experimental profiles use this
same policy. Other default behavior remains unchanged.

An ordinary item absent from the source is absent from the output, including an
item that was consumed completely. Output order is deterministic; order does not
claim to reproduce the source menu. Equipment remains a separate character field.
For DS, each ordinary category writes its ID and count bytes and zeroes unused
entries. For SNES, ordinary entries fill non-key positions while every template
key ID/count byte stays at its original position. The DS key array and every
entry's fourth byte remain byte-identical to the template.

Both selected slots must be checksum-valid and pass raw inventory validation.
The strict policy rejects unknown/dummy/DS-only IDs, duplicate IDs, half-empty
ID/count pairs, counts outside `1..99`, misplaced DS categories, and nonzero DS
ordinary fourth bytes. These are errors that prevent output, including when the
uncertain entry belongs to the template. There is no clamping, dropping,
preservation fallback, or speculative interpretation of a fourth byte. Key
entries are validated too; a genuine source/template key quantity difference is
reported while target key bytes remain preserved.

Raw validation precedes normalization: the permissive decoders omit entries when
either ID or count is zero and do not retain DS fourth bytes. Their normalized
lists alone cannot establish strict transport safety. See
[inventory state](../../src/saveconv/games/chrono_trigger/inventory_state.py) and
[the source inventory planner](../../src/saveconv/games/chrono_trigger/planners/source_inventory.py).

## Checkpoint fingerprints

Checkpoint recognition excludes validated ordinary item IDs/counts. For hashing
only, SNES retains an ordered key ID/count projection, so game sorting can move a
key across ordinary entries without changing the checkpoint identity. Actual
writes still preserve the target key's physical position. DS key-array bytes and
all fourth bytes remain in the fingerprint.

The separately established SNES menu/battle RNG byte at `0x5AD` is excluded.
Secondary locations remain bound: the `post_organ_return` reference records the
observed return-save family instead of masking its different secondary X byte.
Malformed inventories cannot receive this normalization. Story, roster, key
state, and other opaque fields retain their guard requirements; ordinary item
mapping does not establish key/event or general story equivalence.

## Fidelity limits

The default forward policy still keeps shared template items absent from the
source; the strict profiles remove those extras. Both policies preserve template
keys, and default forward merging can also retain DS-only items. Strict ordinary
counts therefore do not mean a full-state or key-item-faithful conversion.
The [checkpoint validation](cathedral-checkpoint-validation.md) records actual
runtime scope. An offline count/checksum test does not establish an indefinitely
repeatable playthrough or correct effects for every item.

## Required regression behavior

- An equipped item does not reduce a spare copy already present in the source bag.
- Shared source quantities replace unambiguous matching template quantities.
- New source items append deterministically; capacity loss is explicit.
- DS-only, absent-source, and duplicate-template cases remain visible in reports.
- Count clamping and unsupported IDs produce losses rather than silent changes.
- Source-only key items are not inserted; the entire template key-item array stays unchanged.
- Only explicit inventory writes and the selected checksum change.

These tests establish merge behavior; gameplay and story consequences need
in-game evidence under the [implementation plan](implementation-plan.md).

Strict-profile regressions additionally cover complete item depletion, preserved
key byte positions, source and target raw anomalies, and refusal to write a
partial output. The offline fixture runner in the
[operator guide](operator-guide.md#offline-inventory-fixture-validation) verifies
independently declared ordinary counts and declared-byte-only changes.

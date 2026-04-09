# Real-Save Validation

This document records what the current Chrono Trigger DS adapter has been validated
against using real local raw `.sav` files.

It is intentionally narrower than full reverse engineering. The goal here is to
decide whether the raw-adapter gate is complete enough to unblock wrapper work,
not to claim that all DS field semantics are solved.

## Scope

This validation pass covers:
- raw DS file acceptance and header handling
- per-slot checksum interpretation
- slot-local addressing against real saves
- extraction of currently owned/decoded fields
- behavior on mixed populated vs placeholder-like slots
- explicit boundaries for what remains unverified

This validation pass does **not** close:
- full DS party roster verification
- DS item/status/progress reverse engineering
- any write behavior beyond checksum recomputation in controlled tests

## Local Fixtures Used

Ignored local fixtures under `local-data/saves/chrono-trigger-ds/`:

- `chrono-trigger-ds-raw-early-slot1.sav`
- `party-order/ct-ds-party-order-crono-frog-lucca.sav`
- `party-order/ct-ds-party-order-crono-lucca-frog.sav`

Generated local artifacts:
- sibling `.inspect.json` snapshots for each raw save
- `party-order/ct-ds-party-order-crono-frog-lucca__vs__crono-lucca-frog.compare.json`
- `party-order/analysis.md`

## What Real Saves Confirmed

### File-Level Behavior

- The adapter accepts real raw DS saves with the expected header marker.
- Real saves use the expected visible-slot addressing formula: `0x28 + slot_index * 0x2800 + local_offset`.
- The adapter correctly parses a real file containing one populated slot and two placeholder-like slots.

### Slot-Level Behavior

Across all current real fixtures:
- slot 1 is checksum-valid and warning-free
- slots 2 and 3 are checksum-invalid, placeholder-like, and safely preserved as non-usable data
- the adapter keeps unknown/placeholder content explicit instead of silently normalizing it into a usable save

### Confirmed Field Extraction on Real Saves

Real-save inspection currently exercises and decodes:
- money
- save count
- silver points
- cat food
- character names
- Epoch name
- party bytes

Observed real values include:
- early save slot 1: `gold=619`, `save_count=1`, `party_ids=[0, 2, 128]`
- party-order save A slot 1: `gold=1035`, `save_count=3`, `party_ids=[0, 4, 2]`
- party-order save B slot 1: `gold=1035`, `save_count=2`, `party_ids=[0, 2, 4]`

## Controlled-Pair Result

One real before/after pair was captured for party-order work:
- before: `Crono, Frog, Lucca`
- after: `Crono, Lucca, Frog`

What that pair corroborates:
- DS party bytes for the changed second and third positions are at local `0x0D39` and `0x0D3A`
- `0 = Crono`
- `2 = Lucca`
- `4 = Frog`

What that pair does **not** prove cleanly:
- it also changed `save_count`
- it changed unknown slot-local bytes at `0x0D4C`, `0x0D5C`, `0x0D70`, and `0x21E8`
- it changed bytes in the raw tail outside the visible slot region

So the pair is useful real evidence, but not a clean single-variable proof for CT-009.

## Explicit Boundaries

The following remain unresolved and are intentionally deferred:

- full DS party roster verification beyond the corroborated IDs above
- empty-sentinel behavior across all party positions
- semantics of the unknown slot-local bytes near the party/resource region
- semantics of the tail bytes outside the visible slot region
- DS item dictionaries
- DS status blocks
- DS story/location fields

## Gate Decision

`CT-002A` is complete enough to unblock `CT-003`.

Reasoning:
- the raw adapter has now been exercised against real `.sav` files
- a real baseline and a real before/after pair are both captured and documented
- the adapter's current boundaries are explicit
- the unresolved items are semantic reverse-engineering questions for later tickets, not blockers for `.dsv` unwrap/rewrap work

## Follow-On Tickets

Still pending after this validation pass:
- `CT-003` for `.dsv` unwrap/rewrap
- `CT-009` for controlled party-ID verification
- `CT-010` through `CT-012` for DS field reverse engineering

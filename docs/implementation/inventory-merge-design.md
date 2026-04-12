# Inventory Merge Design

This note defines the missing piece between the completed SNES→DS item crosswalk
and any future inventory write enablement.

The core rule is simple:

- the crosswalk is already good enough to translate SNES items into DS item IDs
- the DS inventory layout is already good enough to parse and preserve
- the unsolved problem is safe merge behavior inside a real DS template slot

This document focuses on that merge behavior.

## Scope

This design covers SNES -> DS inventory writes only.

It does not attempt to solve:

- DS-exclusive item creation
- DS -> SNES inventory conversion
- story/event/item-unlock semantics outside the visible inventory arrays
- Arena / Lost Sanctum / Dimensional Vortex side-state

## Current Boundary

What is already true in the repo:

- the crosswalk is implemented in
  [crosswalk.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/crosswalk.py)
- DS inventory arrays are known to be category-separated `u16 id + u16 count`
  entries
- character equipment writes are already handled separately in the characters
  planner
- the inventory planner remains blocked because merge semantics are not yet safe

That separation is intentional. Inventory writes should not be enabled until the
merge contract is explicit and testable.

## Why Merge Is Hard

SNES and DS treat inventory differently:

- SNES stores one flat inventory with equipped items still present in that flat
  list
- DS stores six category arrays and keeps equipped items out of those arrays

So a future inventory planner cannot simply:

1. crosswalk each SNES item,
2. overwrite the DS arrays,
3. call the result done

That would risk stomping:

- DS-exclusive items with no SNES source
- target-only quantities or unlock state
- ordering and padding assumptions inside category arrays
- equipped/unequipped balance if the target template carries items the source
  does not model

## Design Goals

The merge must:

- preserve every target-only DS-exclusive item
- preserve every target item whose SNES equivalent is unknown or unmapped
- avoid double-counting items already represented in DS equipment slots
- keep category arrays internally well-formed
- stay deterministic and explainable in the conversion report

The merge must not:

- invent DS-exclusive items from SNES source data
- drop target-only DS items silently
- assume array order is semantically irrelevant unless tests prove it
- widen write ownership beyond the category arrays themselves

## Three-Layer Model

Future implementation should keep these layers separate.

### Layer 1 — Crosswalk correctness

Input:
- SNES global item ID

Output:
- DS category
- DS category-prefixed ID

Owner:
- [crosswalk.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/crosswalk.py)

This layer is already in good shape.

### Layer 2 — DS layout correctness

Input:
- raw DS slot bytes

Output:
- six DS category arrays as ordered `(id, count)` entry lists

Owner:
- DS adapter parsing and any future DS inventory helper module

This layer must answer only structural questions:

- where arrays start
- how long they are
- how empty entries are represented
- how ordering is preserved on re-encode

### Layer 3 — Merge semantics

Input:
- SNES inventory/equipment state
- DS target inventory arrays
- DS target character equipment

Output:
- explicit DS inventory writes
- explicit losses/preservations for anything not safely merged

Owner:
- inventory planner

This is the actual missing feature.

## Proposed Merge Contract

The safest future v2 merge should operate category-by-category.

### Step A — Build normalized SNES source counts

For each SNES inventory slot:

1. ignore empty entries
2. crosswalk to DS category-prefixed ID
3. accumulate quantity by `(category, ds_id)`

Then subtract equipped copies derived from SNES character equipment:

- weapon
- armor
- helmet
- accessory

Result:
- SNES source becomes six category count maps for unequipped items only

If equipped subtraction would drive a count below zero:

- clamp to zero for the merge input
- emit an explicit informational issue because the fixture is inconsistent or
  the layout assumption is wrong

### Step B — Decode target DS category arrays

For each DS category array:

1. parse every non-empty entry in order
2. keep both:
   - ordered entry list
   - accumulated count map

This gives the merge access to:

- target quantities
- target ordering
- target-only DS-exclusive entries

### Step C — Partition target entries

For each target DS item:

- if it has no SNES equivalent, mark it `target_only_preserve`
- if it has a SNES equivalent but the source count is zero, mark it
  `target_overlap_not_in_source`
- if it has a SNES equivalent and the source count is non-zero, mark it
  `merge_candidate`

This split is critical because the future policy may treat those buckets
differently.

### Step D — Apply the default safe merge policy

The recommended default safe policy is:

- for `merge_candidate`, replace target quantity with the normalized SNES source
  quantity
- for `target_only_preserve`, keep the target entry untouched
- for `target_overlap_not_in_source`, preserve by default in the first shipping
  version of inventory writes unless fixtures prove removal is safe

That policy is intentionally conservative.

Why preserve `target_overlap_not_in_source` initially:

- a missing SNES item may reflect crosswalk gaps or SNES/DS progression mismatch
- silently deleting it could destroy legitimate target template state
- preservation is safer than subtraction until controlled fixtures prove the
  desired destructive behavior

## Array Re-encoding Rules

The merged category arrays should be re-encoded with these rules:

1. keep preserved target entries in their existing relative order
2. update quantities in place for merge candidates that already exist in target
3. append any new source-derived items that were absent from target
4. zero-fill the remaining capacity

This gives a deterministic ordering rule without pretending we know more than we
do.

If category capacity is exceeded:

- keep preserved target entries first
- then keep existing overlap entries
- then append new source-only entries until capacity is full
- emit explicit losses for every dropped source-derived entry

This is ugly, but it is auditable and deterministic.

## Non-Goals For First Shipping Inventory Merge

The first shipping version should not try to:

- sort category arrays into a new canonical order
- delete target overlap items absent from source
- merge DS-exclusive consumables into SNES logic
- infer story-based item unlock state
- rewrite anything outside the six category arrays

That restraint is what keeps the feature compatible with the project’s
template-first safety model.

## Planner / Report Shape

The future inventory planner should emit:

- explicit writes to DS category array entries only
- preserve-target notes for:
  - DS-exclusive items
  - target overlap items preserved because deletion is not yet safe
- losses for:
  - unknown SNES IDs
  - dummy items
  - capacity overflows

Recommended issue classes:

- `inventory.unmapped_source_id`
- `inventory.dummy_source_id`
- `inventory.target_only_preserved`
- `inventory.target_overlap_preserved`
- `inventory.capacity_overflow`
- `inventory.equipped_count_underflow`

## Acceptance Criteria For Implementation

A future inventory-write implementation should not land until tests cover:

1. empty SNES inventory with non-empty target arrays
   - target-only DS items preserved
   - no accidental destructive zeroing

2. source items already present in target arrays
   - quantity replaced deterministically

3. source items absent from target arrays
   - appended deterministically

4. DS-exclusive target items
   - preserved exactly

5. equipped subtraction
   - equipped copies not duplicated in inventory arrays

6. capacity overflow
   - explicit losses emitted
   - encoding remains structurally valid

7. non-target DS bytes
   - unchanged outside the planned category-array writes

## Recommended Implementation Shape

When this is built, prefer:

- a small DS inventory helper module under `adapters/` or `games/chrono_trigger/`
  that handles category decode/encode only
- one inventory planner that operates on normalized count maps plus ordered target
  entries
- no merge logic inside the writer

That keeps the same adapter/planner/writer boundary the project already uses
successfully elsewhere.

## Current Working Conclusion

This design is now implemented in the default
`chrono_trigger.ds.default` migration profile.

Current boundary:

- the planner owns the six DS inventory category arrays when source inventory is
  mapped and the target template inventory decodes cleanly
- duplicate shared target IDs, DS-exclusive items, and other preserve-target
  cases remain explicit plan issues instead of silent rewrites
- the legacy conservative `safe_v1` profile still leaves inventory untouched

The next inventory milestone is no longer designing the merge contract. It is
deciding whether the current default inventory write surface is ready for any
wider exposure after more end-to-end validation and operator polish.

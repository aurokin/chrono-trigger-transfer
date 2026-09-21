# Real-Save Validation

This document records what the current Chrono Trigger DS adapter has been validated
against using real raw `.sav` files from both local captures and public fixture intake.

It began as the raw-adapter gate needed to unblock wrapper work. It now also
records the evidence that closed CT-009 and verified active-party roster ordering.

## Scope

This validation pass covers:
- raw DS file acceptance and header handling
- per-slot checksum interpretation
- slot-local addressing against real saves
- extraction of currently owned/decoded fields
- behavior on mixed populated vs placeholder-like slots
- explicit boundaries for what remains unverified

This validation pass does **not** close:
- DS item/status/progress reverse engineering
- any write behavior beyond checksum recomputation in controlled tests

## Local Fixtures Used

Ignored local fixtures under `local-data/saves/chrono-trigger-ds/` plus the
validated public corpus under `local-data/agent-ingest/claude-findings/saves/`
and its manifest-backed working subset:

- `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json`

- `chrono-trigger-ds-raw-early-slot1.sav`
- `party-order/ct-ds-party-order-crono-frog-lucca.sav`
- `party-order/ct-ds-party-order-crono-lucca-frog.sav`
- `public-candidates/dethguild-ct.sav`
- `public-candidates/reddit-drastic-ct.sav`
- `gamefaqs/chrono-trigger.18484.sav`
- `gamefaqs/chrono-trigger.18485.sav`
- `gamefaqs/chrono-trigger.18486.sav`
- `gamefaqs/chrono-trigger.18490.sav`
- `gamefaqs/chrono-trigger.18311.trimmed.sav`
- `gamefaqs/chrono-trigger.18394.trimmed.sav`
- `gamefaqs/chrono-trigger.22851.trimmed.sav`
- `gbatemp-jp-ct.trimmed.sav`

Generated local artifacts:
- sibling `.inspect.json` snapshots for each raw save
- `party-order/ct-ds-party-order-crono-frog-lucca__vs__crono-lucca-frog.compare.json`
- `party-order/analysis.md`

Additional preserved supporting DS artifacts outside that canonical working subset:
- `chrono_trigger_desmume.ds1`
- `chrono_trigger_desmume_flash_extracted.bin`

These are now classified in the local Stream A disposition note:
- [archive-usage-plan.md](../../local-data/agent-ingest/claude-findings/archive-usage-plan.md)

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
- GBAtemp JP slot 1: solo `Crono`
- GBAtemp JP slot 2: `Crono, Marle, Frog`
- public corpus coverage also includes `Robo`, `Ayla`, and `Magus`

## Party Verification Result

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

That pair was not enough by itself, but the later public corpus filled in the remaining roster identities:
- `1 = Marle`
- `3 = Robo`
- `5 = Ayla`
- `6 = Magus`
- `0x80 = empty padding marker`

Result: CT-009 is now closed for active-party decoding and writing. The remaining open work near this region is the meaning of adjacent unknown metadata, not the party-byte roster order.

## Explicit Boundaries

The following remain unresolved and are intentionally deferred:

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

Completed since the original adapter gate:
- `CT-003` for `.dsv` unwrap/rewrap
- `CT-009` for active-party roster verification

Current status after later follow-on work:
- `CT-010` is integrated for the item crosswalk
- `CT-011` remains partial: runtime checks corrected HP/MP/level and accuracy/evasion; EXP/next-level distance, growth baselines, and base/effective HP are now mapped; learned-tech/TP gates remain unresolved. See [character validation](character-fidelity-validation.md).
- `CT-012` is partially integrated; timer, DS map ID, and DS packed position now have read-side extraction on checksum-valid slots, but world/map write splitting, story flags, and era mapping remain unresolved

Dedicated follow-on validation notes now exist for the partially integrated work:
- [status-block-validation.md](status-block-validation.md)
- [progress-validation.md](progress-validation.md)

For the SNES side, the normalized local archive now also carries a shortlist-backed
regression corpus under:
- `local-data/agent-ingest/claude-findings/saves/fixtures.snes.manifest.json`

That shortlist spans early, midgame, late, endgame, and one mixed valid/invalid-slot
edge case, and is the current Stream D input for SNES parser/inspection hardening.

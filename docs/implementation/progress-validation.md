# Progress Validation

This note records the current evidence boundary for `CT-012`.

It is intentionally conservative. The question is not “what progress/location
research exists,” but “what progress bytes are validated strongly enough to be
owned today.”

## Scope

This note covers the currently implicated DS progress fields:

- timer at slot-local `0x0D4C`
- timer mirror at slot-local `0x21E8`
- candidate map/location word at slot-local `0x0428`
- candidate packed position word at slot-local `0x042A`
- candidate era/world word at slot-local `0x204A`

## Corpus Used

The current validation set is the same DS raw corpus summarized in
[real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md),
plus the copied location-analysis note:

- `local-data/agent-ingest/claude-findings/ds-location-analysis.md`

That copied note is useful evidence, but not a shipping contract on its own.

## Confirmed Owned Fields

The current evidence is strong enough to keep only the timer fields in owned
write territory:

- `0x0D4C`: total seconds (`u32le`)
- `0x21E8`: mirror of the same timer value

These fields are already reflected in:

- [confirmed_ds_offsets.json](/home/auro/code/chrono_trigger_transfer/data/confirmed_ds_offsets.json)
- [progress.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/planners/progress.py)
- [ds.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/ds.py)

The current read-side boundary now matches that evidence:

- `canonical.progress.timer` is decoded directly from DS raw saves
- `inspect-ds-raw` exposes timer canonically
- timer mirror, map, packed position, and era remain inspection-time candidates
  under `exploration.progress_candidates`

## Candidate But Not Owned Fields

The current corpus suggests:

- `0x0428` is a plausible map/location field
- `0x042A` is a plausible packed X/Y field
- `0x204A` is a plausible era/world indicator

That is useful for future work, but it is not yet enough for owned writes.

Why they remain preserved:

- the source SNES world word still carries unresolved era semantics
- the era crosswalk is incomplete
- the position field is not yet validated enough to ship as a write contract
- story/event flag interactions remain unmapped

## Current Planner Boundary

The committed progress planner therefore:

- writes timer
- writes timer mirror
- preserves world/map
- preserves position
- preserves story state

This matches the current non-default `safe_v2` boundary and keeps the shipped
default `safe_v1` narrower still.

## Current Shipping Consequence

- `safe_v1`: does not write progress/location fields
- `safe_v2`: writes only timer + mirror

## Remaining CT-012 Work

To close `CT-012` fully, we still need:

- stronger map/location confirmation at `0x0428`
- a validated coordinate contract for `0x042A`
- a fuller era crosswalk for `0x204A`
- a trustworthy map of DS story/event fields

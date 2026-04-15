# Progress Validation

This note records the current evidence boundary for `CT-012`.

It is intentionally conservative. The question is not “what progress/location
research exists,” but “what progress bytes are validated strongly enough to be
owned today.”

## Scope

This note covers the currently implicated DS progress fields:

- timer at slot-local `0x0D4C`
- timer mirror at slot-local `0x21E8`
- map/location word at slot-local `0x0428`
- packed position word at slot-local `0x042A`
- candidate era/world word at slot-local `0x204A`

## Corpus Used

The current validation set is the same DS raw corpus summarized in
[real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md),
plus the copied location-analysis note:

- `local-data/agent-ingest/claude-findings/ds-location-analysis.md`

That copied note is useful evidence, but not a shipping contract on its own.

## Confirmed Read-Side Fields

The current evidence is strong enough to promote these DS fields into canonical
read-side extraction:

- `0x0D4C`: total seconds (`u32le`)
- `0x21E8`: mirror of the same timer value
- `0x0428`: map/location ID (`u16le`)
- `0x042A`: packed `X | (Y << 8)` position word

These fields are already reflected in:

- [confirmed_ds_offsets.json](/home/auro/code/chrono_trigger_transfer/data/confirmed_ds_offsets.json)
- [progress.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/planners/progress.py)
- [ds.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/ds.py)

The current read-side boundary now matches that evidence:

- `canonical.progress.timer` is decoded directly from DS raw saves
- `canonical.progress.world.map_id` is decoded directly from checksum-valid DS raw slots
- `canonical.progress.position` is decoded directly from checksum-valid DS raw slots
- `inspect-ds-raw` exposes timer, map, and packed position canonically on
  checksum-valid slots
- `exploration.progress_candidates` still carries the raw timer mirror, map,
  position, and era candidate report for research workflows

The current corpus is strong enough because:

- identical map IDs recur across unrelated saves at the same known locations
- packed X/Y values are stable across unrelated saves at the same location
- the DS map IDs align with the SNES ID space used by the current converter
- the packed-position encoding is consistent with the SNES-side `X | (Y << 8)`
  layout

Representative corpus matches include:

- End of Time: map `464`, position `(24, 22)`
- Lavos / final area: map `474`, position `(11, 60)`
- Leene Square / present-era early game: map `496`, position `(53, 29)`

Across the current checksum-valid corpus:

- `25` slots contribute corroborated timer/map/position observations
- map `464` now appears `11` times and only with era candidate `2`
- map `496` appears `4` times and only with era candidate `5`
- map `502` appears `2` times and only with era candidate `5`
- map `474` appears `8` times and still spans both era candidates `2` and `3`

## Candidate But Not Owned Fields

The current corpus suggests:

- `0x204A` is a plausible era/world indicator

That is useful for future work, but it is not yet enough for owned writes.

Current observed era values are:

- `2` on End of Time saves
- `3` on Day of Lavos / 1999 AD saves
- `5` on present-era / 1000 AD saves

But one public slot still shows a Lavos-area map (`474`) with era `2`, while
seven other Lavos-area saves use era `3`. That makes the field informative but
not stable enough yet for canonical promotion or writes.

Why they remain preserved:

- the source SNES world word still carries unresolved era semantics even though
  the DS map field itself is now corroborated on read
- the era crosswalk is incomplete
- story/event flag interactions remain unmapped

## Current Planner Boundary

The committed progress planner therefore:

- writes timer
- writes timer mirror
- preserves world/map
- preserves position
- preserves story state

This matches the current default migration boundary while preserving the legacy
conservative profile as a narrower compatibility/debug option.

## Current Shipping Consequence

- `chrono_trigger.ds.default`: for progress/location fields, writes only timer + mirror
- `chrono_trigger.ds.safe_v1`: legacy conservative profile that does not write progress/location fields

## Archive-Only Closure Posture

The current archive is now strong enough to close the "keep comparing the same
public progression pairs" loop for CT-012.

That closure is also narrow:

- timer, map ID, and packed position are now read-safe on checksum-valid slots
- `0x204A` remains a useful era/world candidate, but not a promoted field
- the current archive is near-exhausted for story/event narrowing without
  cleaner controlled pairs

So CT-012 can still progress by tightening the boundary between read-safe,
candidate, and preserve-target fields, but broader write ownership is still
blocked on better fixtures or ROM-derived confirmation.

## Remaining CT-012 Work

To close `CT-012` fully, we still need:

- a fuller era crosswalk for `0x204A`
- a trustworthy map of DS story/event fields
- enough evidence to split SNES world semantics from DS era cleanly for writes

The strongest current lead for the story/event side is still the staged
`18484 -> 18485` public pair, but it is a mixed progression change rather than a
story-only change. It is useful for narrowing hotspot regions, not for closing
story/event semantics by itself.

A broader compare sweep over additional public pairs still did not isolate a
cleaner story-only region than that original lead. In practice, the current
archive now looks close to exhausted for CT-012 story/event narrowing unless we
obtain cleaner before/after fixtures that hold map, party, and resources steadier.

## Current Product Consequence

This pushes the current product strategy toward template compatibility rather
than direct story-byte ownership.

With the current evidence, the most realistic near-term path to a useful DS
migration is:

- preserve story/event bytes from a compatible DS template
- migrate owned player-state fields from SNES
- select that template from a small progression-band-aware catalog

The current local banding note for that approach is:

- `local-data/agent-ingest/claude-findings/ct-012-progression-bands.md`

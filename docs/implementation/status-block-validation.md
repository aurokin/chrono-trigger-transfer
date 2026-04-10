# Status Block Validation

This note records the current evidence boundary for `CT-011`.

It does not widen the shipping write surface by itself. Its job is to explain
which DS character-status fields are corroborated strongly enough to support the
current non-default `chrono_trigger.ds.safe_v2` profile, and which fields must
still be preserved.

## Scope

This note covers the 7 DS character status blocks at:

- slot-local `0x045C + i * 0x60`
- 7 blocks
- 96 bytes per block

It does **not** claim:

- a confirmed DS MP field
- a confirmed DS EXP write field
- full semantics for every byte inside the 96-byte block

## Corpus Used

The current validation set comes from the local/public DS raw corpus documented in
[real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md),
especially:

- `public-candidates/dethguild-ct.sav`
- `public-candidates/reddit-drastic-ct.sav`
- GameFAQs raw extractions
- `gbatemp-jp-ct.trimmed.sav`

The strongest deeper analysis came from the copied note at:

- `local-data/agent-ingest/claude-findings/ds-stat-block-analysis.md`

That local note is not the source of truth by itself, but it does summarize the
cross-save evidence we validated and then promoted into repo-owned code/docs.

## Confirmed Block Layout

The current committed boundary for write-owned DS character fields is:

- `+0x08`: current HP (`u16le`)
- `+0x0A`: max HP (`u16le`)
- `+0x0C`: level (`u16le`)
- `+0x0E`: level copy (`u16le`)
- `+0x10`: max HP mirror (`u16le`)
- `+0x12`: base power
- `+0x13`: base stamina
- `+0x14`: base speed
- `+0x15`: base magic
- `+0x18`: base hit
- `+0x19`: base evade
- `+0x32`: weapon (`u16le`, category-prefixed)
- `+0x34`: armor (`u16le`, category-prefixed)
- `+0x36`: helmet (`u16le`, category-prefixed)
- `+0x38`: accessory (`u16le`, category-prefixed)
- `+0x44`: current power
- `+0x45`: current stamina
- `+0x46`: current speed
- `+0x47`: current magic
- `+0x4A`: current hit
- `+0x4B`: current evade

The current code reflects exactly that subset in:

- [confirmed_ds_offsets.json](/home/auro/code/chrono_trigger_transfer/data/confirmed_ds_offsets.json)
- [characters.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/planners/characters.py)

## Confirmed Behavioral Invariants

Across the current corpus, the following invariants are strong enough to support
the current non-default v2 write boundary:

- `level_copy` tracks `level`
- `max_hp_mirror` tracks `max_hp` in the observed saves
- current/base stat ordering is stable across the tested saves
- DS equipment slots use the category-prefixed `u16` IDs already modeled by the
  committed item/equipment crosswalk

The current planner therefore:

- writes the confirmed stat/equipment subset
- records `level_copy` as a derived mirror
- preserves EXP
- preserves MP

## Explicitly Preserved Fields

The following fields remain out of write ownership:

- EXP at `+0x1C`
  Reason: still only `probable` in
  [confirmed_ds_offsets.json](/home/auro/code/chrono_trigger_transfer/data/confirmed_ds_offsets.json)
- current MP
  Reason: DS offset still unknown
- bytes at `+0x16` and `+0x17`
  Reason: likely stat-like, but not confirmed strongly enough to own
- all other unmapped bytes inside each 96-byte block

## Current Shipping Consequence

- `safe_v1`: does not write DS status blocks
- `safe_v2`: can write the confirmed subset above, but remains non-default

This is intentionally a validation-first state, not a promise that the broader
status-block surface is solved.

## Remaining CT-011 Work

To close `CT-011` fully, we still need:

- a confirmed MP offset
- stronger EXP confirmation if we want to own that write
- a documented decision on whether bytes `+0x16` / `+0x17` are writable or must
  remain permanently preserved


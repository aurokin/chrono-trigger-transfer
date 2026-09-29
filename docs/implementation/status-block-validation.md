# Status Block Validation

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

> **Superseded status interpretation (2026-09-21).** Retained as historical
> archive evidence. Runtime cartridge-load checks established that `+0x0C` and
> `+0x0E` are max/current MP, not level/level-copy; level is `u8 +0x19`.
> HP ordering and accuracy/evasion offsets were also wrong in the old map.
> Consequently, archive conclusions based on the old level or stat fields
> (including EXP-versus-level comparisons and the failed MP search) must be
> reassessed. See [runtime mapping corrections](runtime-mapping-corrections.md)
> for the initial corrections, then [character validation](character-fidelity-validation.md)
> for confirmed EXP/next-level distance, growth baselines, and base/effective HP.
> Preserved-EXP and mirror claims below are historical, not current policy.

The remainder preserves the original, superseded CT-011 assessment. References
to “current” fields or planners below mean the implementation at that earlier
time; linked code and maps now contain the corrected implementation.

It does not widen the shipping write surface by itself. Its job is to explain
which DS character-status fields are corroborated strongly enough to support the
current default `chrono_trigger.ds.default` migration profile, and which fields must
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
[real-save-validation.md](real-save-validation.md),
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

- [confirmed_ds_offsets.json](../../data/confirmed_ds_offsets.json)
- [characters.py](../../src/saveconv/games/chrono_trigger/planners/characters.py)

That machine-readable offset file now also records `current_mp` explicitly as
`unknown` rather than leaving the gap implicit.

## Confirmed Behavioral Invariants

Across the current corpus, the following invariants are strong enough to support
the current default migration write boundary:

- `char_id` at `+0x00` is a stable roster index (`0..6`) on populated slots
- `level_copy` tracks `level`
- `max_hp_mirror` tracks `max_hp` in the observed saves
- current/base stat ordering is stable across the tested saves
- DS equipment slots use the category-prefixed `u16` IDs already modeled by the
  committed item/equipment crosswalk

The `char_id` observation is now stronger than a one-off note:

- across the current local/public corpus, all 25 checksum-valid slots expose the
  expected `0,1,2,3,4,5,6` block ordering across all 175 populated character blocks
- erased/placeholder slots expose `0xFF`
- corrupted trailing slots in the Reddit fixture expose garbage values instead

So `char_id` is useful as a read-side sanity marker for populated-slot parsing,
but it is still not treated as a write-owned field.

The current planner therefore:

- writes the confirmed stat/equipment subset
- records `level_copy` as a derived mirror
- preserves EXP
- preserves MP

## Explicitly Preserved Fields

The following fields remain out of write ownership:

- EXP at `+0x1C`
  Reason: still only provisional in
  [confirmed_ds_offsets.json](../../data/confirmed_ds_offsets.json)
  and public edited saves show widely divergent same-level values
- current MP
  Reason: DS offset still unknown
- bytes at `+0x16` and `+0x17`
  Reason: likely stat-like, but not confirmed strongly enough to own
- bytes at `+0x48` and `+0x49`
  Reason: often track `+0x16` / `+0x17`, but not consistently enough to own
- all other unmapped bytes inside each 96-byte block

## Narrowed Open Questions

The corpus is now strong enough to narrow the remaining CT-011 unknowns:

- EXP at `+0x1C` is very likely a real DS experience field because it scales
  with level across populated slots, but public edited saves show that same-level
  values can diverge drastically. That makes it unsuitable for write ownership
  without a stronger level-curve cross-check.
- bytes `+0x16` / `+0x17` and `+0x48` / `+0x49` are clearly stat-like, but they
  are not a simple mirror pair. Across the current checksum-valid corpus,
  `+0x16/+0x17` matched `+0x48/+0x49` in 169 of 175 populated character-block
  observations. The mismatches are no longer a one-off anomaly: they recur in
  multiple level-99 public slots, especially on Marle, and also appear once on
  Robo. For now they remain read-only exploratory bytes.
- MP is still the largest hard gap. We have not found a candidate DS field with
  enough evidence to promote beyond `unknown`. A coarse corpus scan of the
  remaining non-owned `u16` fields still failed to surface a plausible current-MP
  candidate; the strongest remaining offsets are either too small, too sparse, or
  obviously tied to other unknown clusters.
- the EXP spread is still too large for direct ownership. The promoted public
  raws widened the same-level divergence further, with level-99 Lucca and Marle
  now reaching 9,999,999 EXP in edited saves. That makes EXP even less suitable
  for ownership without a stronger level-curve model or controlled fixtures.

## Current Shipping Consequence

- `chrono_trigger.ds.default`: writes the confirmed subset above
- `chrono_trigger.ds.safe_v1`: legacy conservative profile that does not write DS status blocks

This is intentionally a validation-first state, not a promise that the broader
status-block surface is solved.

## Archive-Only Closure Posture

The current archive is now strong enough to close the "keep mining the same
public/local corpus" loop for CT-011.

That closure is narrow and explicit:

- MP has no viable candidate in the current corpus and remains `unknown`
- EXP stays frozen as `preserve_target` for the current shipping scope
- bytes `+0x16/+0x17` and `+0x48/+0x49` remain exploratory rather than
  mirrorable/write-owned

So CT-011 can still progress as a validation/decision task, but it should not
be treated as a near-term write-surface expansion path without a different
evidence class.

## Remaining CT-011 Work

To close `CT-011` fully, we still need:

- a confirmed MP offset
- either controlled fixtures that narrow EXP enough for ownership, or an explicit
  long-term decision to keep EXP preserve-target
- a documented decision on whether bytes `+0x16` / `+0x17` are writable or must
  remain permanently preserved

## Current Working Decision

Until better controlled fixtures exist, the practical CT-011 posture is:

- MP remains `unknown`
- EXP remains preserve-target for the current default migration scope
- bytes `+0x16/+0x17` and `+0x48/+0x49` are treated as strongly related but not
  mirrorable enough to write

Given the current corpus, EXP should no longer be treated as a near-term promotion
candidate. If it moves later, that should come from controlled fixtures or a
stronger level-curve model, not from additional edited endgame saves.

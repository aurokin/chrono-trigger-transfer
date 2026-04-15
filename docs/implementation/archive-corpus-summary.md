# Archive Corpus Summary

This note records the current corpus-level output from the repo's local-data
tooling pass.

Run date:

- `2026-04-13`

Primary inputs:

- `uv run ct-convert index-fixture-corpus local-data`
- `uv run ct-convert summarize-ds-inspection-reports ...`
- `uv run ct-convert summarize-ds-compare-reports ...`

This run predates the newer compare-report aggregate fields for
`watch_window_hit_counts` and `status_candidate_family_hit_counts`. Refresh the
summary after the next controlled-pair intake if you need corpus-level counts
for those newer diagnostics.

This is the repo-owned aggregate view for archive-only evidence. Per-family
notes like `status-mp-archive-pass.md` and
`progress-map-vs-story-archive-pass.md` still matter, but they should feed into
this summary rather than replace it.

## Corpus Inventory

`index-fixture-corpus local-data` currently reports:

- `47` candidate fixture files indexed cleanly
- `27` DS raw saves
- `20` SNES raw saves
- `0` `.dsv` fixtures in the current local corpus
- `0` probe/index errors

Current implication:

- the repo already has enough raw save coverage for archive-only hypothesis
  testing
- the main archive gap is no longer fixture count
- the gap is controlled evidence quality for the remaining semantic questions

## DS Inspection Snapshot Coverage

`summarize-ds-inspection-reports` currently covers:

- `15` DS inspection reports
- `45` total DS slot records

Slot-state counts:

- `31` `valid`
- `11` `placeholder_like`
- `2` `invalid_checksum`
- `1` `unknown`

Checksum validity across the saved slot reports:

- `32` checksum-valid
- `13` not checksum-valid

This is enough to support corpus-level read-side conclusions, but it also means
that a meaningful fraction of the saved archive is still placeholder or
checksum-invalid noise rather than clean ownership evidence.

## Current DS Read-Side Baseline

Across the current DS inspection corpus, the saved reports consistently support
these conclusions:

- `canonical.characters.current_mp` remains `unknown` in every slot where the
  modern character block is present.
- `canonical.characters.exp` remains `provisional` in every slot where the
  modern character block is present.
- `canonical.progress.story_state` remains `unknown` everywhere.
- `canonical.progress.world` and `canonical.progress.position` are confirmed
  when the slot is modern enough and checksum-valid enough to expose them, but
  they are still not write-owned.
- `canonical.progress.timer` is confirmed where the slot supports the modern
  read path.

Presence counts in the saved DS inspection reports:

- `canonical.characters`: `33`
- `canonical.progress.timer`: `29`
- `canonical.progress.world`: `26`
- `canonical.progress.position`: `26`

That split matches the current repo posture:

- character-block reads are stronger than progression semantics
- timer is stronger than world/position
- world/position reads are ahead of story/era ownership

## Candidate Distribution Snapshot

The current DS inspection corpus is still useful for recurring candidate
signals, even when it is not strong enough for write promotion.

Most frequent candidate values:

- map candidate `464`: `11`
- map candidate `474`: `8`
- packed position candidate `(24, 22)`: `11`
- packed position candidate `(11, 60)`: `8`
- era candidate `2`: `12`
- era candidate `3`: `7`
- era candidate `5`: `7`

These counts are descriptive, not dispositive. They are dominated by the
current local corpus mix, not by controlled fixtures. In particular, they do
not resolve the existing `0x204A` instability because map `474` still appears
with conflicting era values.

## Warning Profile

The most common saved DS inspection warnings are:

- `13` occurrences of unsupported DS Shift_JIS bytes rendered as replacement text
- `12` occurrences of unknown DS party IDs preserved in
  `native.source.format_specific.unknown_party_ids`

These warnings are expected archive noise. They are useful for triage, but they
do not justify widening write ownership.

## Compare-Report Coverage

`summarize-ds-compare-reports` currently sees only:

- `3` saved compare reports
- `1` `clean_candidate`
- `2` `contaminated`

The current compare corpus is therefore too small and too noisy to act as a
general hotspot dashboard.

What it does still support:

- repeated semantic domains in the saved compare archive are `party`,
  `resources`, and `progress`
- the only recurring unknown local range is slot-local `0x0D5C..0x0D5C`
  (`3420` decimal), which appeared twice

Current implication:

- compare-report aggregation is useful
- the archive does not yet contain enough clean compare pairs to replace
  controlled fixture work
- `0x0D5C` remains worth watching as part of the adjacent party/resource
  metadata family, but not strong enough for promotion

## What This Summary Confirms

- `status-mp` is still blocked on a controlled fixture or runtime probing, not
  on more archive mining.
- `status-exp` should remain `preserve_target` for the current shipping scope.
- map and packed-position reads are corroborated at corpus level, but safe write
  ownership is still blocked on era/story separation.
- archive-only compare evidence is still too sparse to close
  `progress-map-vs-story`.

## What Still Needs New Fixtures

- `progress-map-vs-story`
- `status-mp`
- `names-padding`
- `party-region-metadata`

Deferred unless product goals change:

- `status-exp`

## Relationship To Other Notes

Use this note as the aggregate readout for corpus-level evidence.

Use these notes for the family-specific conclusions behind it:

- [reverse-engineering-scoreboard.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/reverse-engineering-scoreboard.md)
- [status-mp-archive-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-mp-archive-pass.md)
- [status-exp-archive-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-exp-archive-pass.md)
- [progress-map-vs-story-archive-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-map-vs-story-archive-pass.md)

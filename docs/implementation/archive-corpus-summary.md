# Archive Corpus Summary

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This note preserves the **2026-04-13 historical tooling output**, not a live
capability report. Counts and parser confidence below describe that run.
[Runtime checks](runtime-mapping-corrections.md) later corrected HP/MP/level,
accuracy/evasion, equipment, and clock mappings. The old MP-unknown result and
EXP-versus-level conclusions do not describe current evidence.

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

This is the preserved aggregate view for that archive-only run. Per-family
notes like `status-mp-archive-pass.md` and
`progress-map-vs-story-archive-pass.md` explain its original conclusions.
New experiments should have separate records rather than rewriting this snapshot.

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

## Historical DS Read-Side Baseline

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

That split described the parser posture at the time:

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

## How to use this snapshot now

The original run established the need for controlled fixtures rather than more
undirected archive mining. Its MP-discovery blocker is closed by runtime
observations; its EXP analysis must be re-evaluated with the corrected level
field. Progression, tech state, combat caches, and remaining name/metadata
semantics subsequently gained bounded evidence, with broader behavior still
open. Current progress and active priorities are in the
[project status](../overview/project-status.md) and [roadmap](../overview/roadmap.md).

## Preserved local evidence index

These inputs remain under ignored `local-data/agent-ingest/claude-findings/`.
They were referenced by the removed duplicate phase plans; retain them as
provenance, not as an independently verified field map.

- Intake and corpus: `ingest-audit.md`, `ct-ds-triage.md`, `save-inventory.md`,
  `archive-usage-plan.md`, `ct-011-ct-012-corpus-matrix.md`.
- Character/item analysis: `ct-011-mp-candidate-hunt.md`,
  `ds-stat-block-analysis.md`, `ds-item-id-analysis.md`,
  `phase2-conversion/inventory-conversion.md`. Status/MP interpretations need
  the corrections above.
- Progression: `ct-012-story-hotspots.md`, `ct-012-progression-bands.md`,
  `ds-location-analysis.md`, `ds-binary-diff-summary.md`.
- Fixture manifests: `saves/fixtures.ds.manifest.json`,
  `saves/fixtures.snes.manifest.json`; the public SNES manifest is separately at
  `local-data/saves/chrono-trigger-snes/public-archives/fixtures.manifest.json`.
- Original comparison: `saves/gamefaqs/chrono-trigger.18484__vs__18485.compare.json`.
- Supporting payload families: `saves/gamefaqs/`, `saves/snes-additional/`,
  `saves/steam/`, `saves/chrono_trigger_desmume.ds1`, and
  `saves/chrono_trigger_desmume_flash_extracted.bin`.

## Relationship To Other Notes

Use this note as the aggregate readout for corpus-level evidence.

Use these notes for the family-specific conclusions behind it:

- [reverse-engineering-scoreboard.md](reverse-engineering-scoreboard.md)
- [status-mp-archive-pass.md](status-mp-archive-pass.md)
- [status-exp-archive-pass.md](status-exp-archive-pass.md)
- [progress-map-vs-story-archive-pass.md](progress-map-vs-story-archive-pass.md)

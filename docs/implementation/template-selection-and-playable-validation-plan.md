# Template Selection And Playable Validation Plan

This note turns the portability-first model into the next concrete
implementation sequence.

The product goal is not only "warn about template quality." It is:

- help the operator choose a believable DS template
- validate that the migrated output still looks playable after the write
- tighten the boundary between "useful template-assisted migration" and
  "full progression ownership still missing"

## Scope

This plan assumes the current committed baseline:

- `chrono_trigger.ds.default` is the shipped default migration profile
- legacy `safe_v1` / `safe_v2` ids remain available only for compatibility and debugging
- `template_compatibility` scoring exists in reports
- `data/progression_band_model.json` and
  `data/portability_matrix.json` are the machine-readable planning inputs

This phase should improve user value without pretending that world/era/story
writes are solved.

## Desired Outcome

At the end of this phase, the app should be able to:

- rank candidate DS templates for one SNES source slot
- explain why one template is better than another
- validate whether the emitted DS save still lands inside a believable
  template/progression band
- surface "playable but template-dependent" outcomes clearly in reports

## Phase 1: Curated Template Set

Objective:
- define the small DS template pool that template selection is allowed to rank

Inputs:
- `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json`
- `local-data/agent-ingest/claude-findings/ct-012-progression-bands.md`
- `data/progression_band_model.json`

Repo-facing outputs:
- one tracked note describing the curated DS template set by band
- one machine-readable template catalog if the note stabilizes

Current status:
- the first tracked catalog now exists in
  [template-catalog.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/template-catalog.md)
  and [ds_template_catalog.json](/home/auro/code/chrono_trigger_transfer/data/ds_template_catalog.json)
- the next code-bearing step is to consume that catalog through a real template
  candidate model instead of more prose-only planning

Acceptance:
- each recommended template is assigned to a DS target band
- supporting-only templates are explicitly marked as such
- obviously weak/outlier templates are excluded from "recommended" ranking

## Phase 2: Template Candidate Model

Objective:
- represent a candidate DS template independently of one conversion run

Implementation targets:
- `src/saveconv/games/chrono_trigger/template_compatibility.py`
- `src/saveconv/games/chrono_trigger/directions/snes_to_ds.py`
- new focused tests under `tests/games/chrono_trigger/`

Required behavior:
- normalize template metadata into a small candidate shape
- keep track of target band, support level, map/position anchor, and source file
- preserve enough detail for later report serialization

Current status:
- the first runtime candidate model now lives alongside the compatibility code
- the curated catalog is available through
  [ds_template_catalog.json](/home/auro/code/chrono_trigger_transfer/data/ds_template_catalog.json)
  and the `TemplateCandidate` parsing/loading helpers
- ranking is now implemented through deterministic candidate scoring helpers
  and the curated catalog loader

Acceptance:
- candidate construction works from decoded DS template slots
- malformed or low-confidence templates fail soft
- supporting-only templates remain distinguishable from trusted anchors

## Phase 3: Ranking And Selection

Objective:
- rank multiple DS templates against one SNES source slot

Implementation targets:
- likely a new helper module near `template_compatibility.py`
- CLI wiring in `src/saveconv/cli.py`
- direction wiring in
  `src/saveconv/games/chrono_trigger/directions/snes_to_ds.py`

Required behavior:
- accept multiple candidate templates or a manifest/catalog entry set
- score each candidate against the same SNES source slot
- sort best-to-worst deterministically
- expose machine-readable reasons for the ranking

Current status:
- ranking helpers now exist in the runtime layer
- the CLI now exposes `rank-ds-templates` for one SNES source slot
- ranked output now also prefers distinct fixture families within the same
  score tier before surfacing additional same-file duplicates
- the current catalog now distinguishes the recurring era-3 final-approach
  family from the staged `18484` mixed-era outlier, and ranking treats that
  outlier as supporting-only context instead of a trusted alternate
- the current catalog now also carries late-open family metadata, and ranking
  uses those cues to separate broad corroborated `464` families from weaker
  mixed-band or single-slot corroboration
- the next follow-on is playable-output validation and policy hardening around
  the ranked result

Acceptance:
- clearly better templates sort ahead of weaker same-family templates
- supporting-only templates never outrank trusted matches with comparable scores
- incompatible templates are easy to distinguish from merely risky ones

## Phase 4: CLI And Report UX

Objective:
- make template choice actionable instead of post-hoc

Implementation targets:
- `src/saveconv/cli.py`
- `schemas/conversion-report.schema.json`
- `src/saveconv/core/plans/report.py`
- `docs/implementation/operator-guide.md`

Candidate UX shapes:
- a new command to rank templates for one SNES slot
- or a `snes-to-ds` mode that accepts a template set and emits ranked candidates

Required behavior:
- ranking output is machine-readable
- chosen template identity is recorded in the report
- report explains when a run used:
  - a trusted template
  - a supporting-only template
  - a risky fallback

Current status:
- `rank-ds-templates` now exposes the ranking path directly
- `auto-snes-to-ds` now picks the best curated template, runs the conversion,
  and records `template_selection` in the report
- ranked candidates now also carry `selection_summary` and
  `recommended_command`, so the JSON output itself tells the operator whether a
  candidate is trusted, override-only, or blocked and which command shape to run
- successful `auto-snes-to-ds` runs now also print a concise stderr summary so
  operators can see the selected template, family, compatibility, party match,
  and spawn-safety posture without opening the JSON report
- real write reports now also include `playable_output_validation`, which
  reparses the emitted DS slot and checks whether it still lands in the
  selected template band
- `outcome_summary` now also records `preservation_posture`, so preserved
  fields are grouped by why they remained on the target template instead of
  being reported only as one flat preserved list
- the curated catalog now also carries family and safe-spawn metadata so ranked
  results can show distinct file families and whether a template anchor is
  trusted, conditional, or supporting-only
- ranking output now also surfaces `source_party` and per-candidate
  `party_match`, so operators can see when a template is winning on party-shape
  fit instead of only band/anchor strength
- the basic scenario matrix around that validation now exists in both
  direction-level and CLI integration coverage, including:
  trusted same-band continuations, risky override-only continuations,
  post-write `shifted` outcomes, post-write `unknown` outcomes, and the
  default-profile inventory-plus-template-preserved-progression path
- the next step is to broaden those scenarios across more curated-band
  combinations rather than only add more one-off happy-path checks

Acceptance:
- operator docs show the shortest path to ranking and selecting a template
- reports distinguish "selected because best available" from "selected and trusted"
- preserved-target outcomes distinguish "source absent" from "still unresolved"
  and "needs stronger evidence"

## Phase 5: Playable-Output Validation

Objective:
- validate the output the way a user experiences it

Implementation targets:
- direction-level tests
- CLI integration tests
- writer-level byte preservation tests where needed

Required scenarios:
- compatible same-band template
- risky but same-family template
- incompatible template rejected or strongly warned
- default-profile inventory merge plus preserved target-only progression state
- post-write shifted output classification
- post-write unknown output classification

Acceptance:
- the emitted slot reparses cleanly
- owned player-state fields match expectations
- unresolved progression/story state remains preserved
- the report captures whether the result is trusted, risky, or unknown

Current status:
- direction-level coverage now exercises `matches_template`, `shifted`, and
  `unknown` playable-output validation outcomes
- CLI integration coverage now exercises:
  `trusted` continuation, `risky` continuation from override-only selection,
  `risky` continuation from post-write band shift, `unknown` continuation from
  post-write unknown-band output, and the default-profile inventory migration
  path with template-preserved progression anchors
- those CLI scenarios now span more than one curated band, including trusted
  `early_present`, trusted `late_open_hub`, and override-only but successful
  `final_approach` anchors
- report-layer coverage now also pins the continuation-status downgrade rules
  so those semantics do not live only in the CLI tests

## Phase 6: Protective Policy Decision

Objective:
- decide whether the tool should merely warn or actively block bad template use

Decision point:
- keep risky/incompatible runs allowed with warnings only
- block clearly incompatible templates by default
- require an explicit override for incompatible templates

This should happen only after ranking and playable-output validation exist.

Current status:
- `auto-snes-to-ds` now blocks curated templates whose policy action is `block`
- real writes now require `--allow-untrusted-template` when the best available
  curated result is only `risky`, `unknown`, `supporting_only`, or only
  conditionally spawn-safe
- dry-run remains available without the override so operators can inspect the
  selected template and report payload first

## Recommended Execution Order

1. Curated template set
2. Template candidate model
3. Ranking and selection
4. CLI/report UX
5. Playable-output validation
6. Protective policy decision

## Not In Scope For This Phase

This phase should not claim:

- owned DS story/event writes
- owned DS era/world writes
- owned DS map/position writes
- fully arbitrary "continue anywhere" migration

If those improve, they should land as separate evidence-backed widening work.

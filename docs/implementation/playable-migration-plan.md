# Playable Migration Plan

> **Historical plan.** The active work order is the
> [implementation plan](implementation-plan.md). Status/MP discovery assumptions
> below were superseded by [runtime mapping corrections](runtime-mapping-corrections.md):
> max/current MP are `+0x0C/+0x0E`, level is `u8 +0x19`, and accuracy/evasion
> offsets are now identified. Retain these older plans as rationale and methods,
> not current mapping authority. EXP remains preserved pending reassessment.

This note reframes the next product goal for the converter.

The question is no longer only “which DS bytes are mapped?” It is:

Can a user take a real SNES save and get a DS save that feels meaningfully
continue-able?

## Product Goal

A migrated DS save should preserve enough player state and progression context
that the result is actually playable, not just structurally valid.

For the current project, that means:

- party, names, gold, and character state transfer correctly
- equipment and inventory transfer correctly
- the resulting DS slot spawns somewhere safe and believable
- the resulting DS story/progression state is compatible with that spawn
- the converter explains when it had to preserve template state instead of
  transplanting source state

## Current Gap

The repo already solves most of the player-state side:

- the default migration profile owns names, Epoch name, gold, save count,
  verified active party, confirmed status writes, timer writes, and
  template-aware inventory writes when a decoded target template is available
- the legacy conservative profile exists only for compatibility/debug work and
  no longer describes the shipping product surface

The remaining product gap is the progression layer:

- era/world
- story/event flags
- safe map/location ownership for writes
- safe position ownership for writes

Without that layer, the converter is still template-assisted rather than a
fully satisfying DS migration for arbitrary SNES saves.

## Inputs We Already Have

The current plan deliberately uses the evidence already in the repo and local
archive.

Tracked inputs:

- [progress-validation.md](progress-validation.md)
- [status-block-validation.md](status-block-validation.md)
- [real-save-validation.md](real-save-validation.md)
- [research-summary.md](../reference/research-summary.md)
- [confirmed_ds_offsets.json](../../data/confirmed_ds_offsets.json)

Local evidence inputs:

- `local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md`
- `local-data/agent-ingest/claude-findings/ct-012-story-hotspots.md`
- `local-data/agent-ingest/claude-findings/ct-012-progression-bands.md`
- `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json`

## Strategy

The fastest route to a useful migration tool is not full story-flag ownership
first. It is:

1. keep migrating player state well
2. model coarse progression and safe-spawn state on the source side
3. preserve unresolved DS story state from a compatible template
4. make template compatibility explicit and evidence-based
5. only widen direct DS progression ownership when the evidence is strong enough

That means the next product bridge is a progression-band-aware template
workflow built on a portability-first model, not on template UX alone.

## Definition Of Done

We should treat a DS output as meaningfully useful only if all of these are
true:

- the converted slot reparses cleanly
- owned player-state fields match the source as expected
- unresolved story/event bytes remain preserved from the DS template
- the selected DS template is from a compatible progression band
- the target spawn map/position is believable for that band
- the report clearly surfaces what was transplanted vs preserved

## Workstreams

### 1. Portability matrix

Use the current evidence to rank unresolved field groups by:

- current ownership
- user value
- bidirectional reuse
- evidence quality
- next action

Immediate output:

- one machine-readable portability matrix in `data/`

### 2. Progression-band matrix

Use the current SNES and DS corpora to group slots into coarse progression
bands instead of chasing exact story flags first.

Immediate output:

- one machine-readable source/target progression-band model in `data/`
- one conservative mapping between current public fixtures and those bands

This model is a portability/planning aid, not a direct claim that those bands
are now write-safe progression ownership.

### 3. Template compatibility model

Build a deterministic compatibility scorer between:

- an SNES source slot
- a candidate DS template slot

Use signals we already expose or can derive safely:

- party composition / roster maturity
- level band
- equipment maturity
- inventory maturity
- current map / position / world cues
- known progression-band membership

Immediate output:

- a design note for compatibility scoring and reporting

### 4. Safe-spawn boundary

Push the current read-side progress work toward one practical question:

What map / position / era combinations are safe enough to treat as trusted
template anchors even before we own those bytes for writes?

Immediate output:

- a shortlist of trusted DS template anchors
- an explicit “safe to use as template band” vs “supporting only” distinction

### 5. End-to-end playable validation

Once progression bands and compatibility exist, validate the output the way a
user experiences it:

- does the slot reparse?
- did player-state move over?
- did template-only story/progression remain intact?
- does the selected template band look compatible with the source?

Immediate output:

- fixture-driven end-to-end tests
- clearer report semantics for “playable but template-dependent”

### 6. Controlled-fixture escalation

Only after the banded-template workflow is in place should the roadmap spend
more heavily on direct story/event ownership.

At that point, the remaining research target becomes narrower:

- controlled before/after pairs that hold map, party, and resources steadier
- controlled era transitions
- controlled MP / EXP fixtures if CT-011 widening is still desired

## Roadmap Consequence

This changes the priority order of the remaining work:

1. portability-first progression modeling
2. progression-band-aware template migration
3. compatibility scoring and reporting
4. fixture-driven playable-output validation
5. only then broader story/event ownership

That sequencing is more aligned with what users actually expect from the tool.

## Immediate Execution Note

The next code-bearing phase is now narrowed further in
[template-selection-and-playable-validation-plan.md](template-selection-and-playable-validation-plan.md).
That plan turns this product goal into a concrete sequence:

1. define the curated DS template set
2. model template candidates explicitly
3. rank and select templates for one SNES source slot
4. expose that selection flow in CLI/report UX
5. add end-to-end playable-output validation

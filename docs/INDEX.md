# Documentation Index

## Start here

- [README](../README.md): current capabilities, limitations, and commands.
- [Implementation plan](implementation/implementation-plan.md): active round-trip
  acceptance target and architectural boundaries.
- [Task board](../plans/task-board.yaml): completed work and remaining gates.
- [Mapping matrix](overview/mapping-matrix.md): current field ownership and unknowns.
- [Conversion strategy](overview/conversion-strategy.md): template patching and
  mapping policy; use the mapping matrix for the current implementation boundary.

## Operating and implementation contracts

- [Operator guide](implementation/operator-guide.md)
- [Mismatch policy](implementation/mismatch-policy.md)
- [Test plan](implementation/test-plan.md)
- [Fixture provenance](implementation/fixture-provenance.md)
- [Inventory merge design](implementation/inventory-merge-design.md)
- [Reverse representability](implementation/reverse-representability.md)
- [Template catalog](implementation/template-catalog.md)
- [IR schema](../schemas/chrono-trigger-ir.schema.json)
- [Conversion-plan schema](../schemas/conversion-plan.schema.json)

Reports expose `outcome_summary` for transferred, preserved, and blocked state.
Lower-level planner arrays explain individual decisions. Compatibility and parser
validation results do not establish that gameplay has been tested.

## Evidence and runtime validation

- [Runtime mapping corrections](implementation/runtime-mapping-corrections.md):
  current HP/MP/level, accuracy/evasion, and equipment evidence.
- [Runtime validation](implementation/retroarch-runtime-validation.md)
- [Real-save validation](implementation/real-save-validation.md)
- [Historical status-block validation](implementation/status-block-validation.md):
  superseded interpretations retained for provenance.
- [Progress validation](implementation/progress-validation.md)
- [Archive corpus summary](implementation/archive-corpus-summary.md)
- [Historical MP archive pass](implementation/status-mp-archive-pass.md)
- [Historical EXP archive pass](implementation/status-exp-archive-pass.md)
- [Controlled map/story fixture](implementation/progress-map-vs-story-controlled-fixture.md)
- [Map/story archive pass](implementation/progress-map-vs-story-archive-pass.md)
- [Open questions and experiments](implementation/open-questions-and-experiments.md)

## Research and format references

- [Research overview](research/README.md)
- [DS ROM analysis](research/nds-rom-analysis.md)
- [SNES ROM cross-reference](research/snes-rom-cross-ref.md)
- [Statistical corpus](research/statistical-corpus.md)
- [Action Replay codes](research/action-replay-codes.md)
- [DS runtime RAM crosswalk](research/ds-runtime-ram-crosswalk.md)
- [DS/Steam gate alignment](research/ds-steam-gate-alignment.md)
- [Steam save decryption](research/steam-save-decryption/README.md)
- [Research summary](reference/research-summary.md)
- [SNES file format](reference/file-format-snes.md)
- [DS file format](reference/file-format-ds.md)
- [Canonical IR](reference/canonical-ir.md)
- [Encoding and pseudocode appendices](appendices/)
- [Machine-readable mappings and models](../data/)

Research hypotheses are not write authorization. Check source provenance and
controlled-fixture evidence before promoting a field to a capability profile.

## Historical plans

These retain useful rationale and research leads, but may describe work that is
already implemented. The active work order is the implementation plan above.

- [Original scope](overview/scope-and-goals.md)
- [Next-phase program](implementation/next-phase-program.md)
- [Reverse-engineering plan](implementation/reverse-engineering-plan.md)
- [Reverse-engineering scoreboard](implementation/reverse-engineering-scoreboard.md)
- [Non-manual research pass](implementation/non-manual-research-pass.md)
- [Playable-migration plan](implementation/playable-migration-plan.md)
- [Template-selection plan](implementation/template-selection-and-playable-validation-plan.md)
- [Steam decryption plan](research/steam-save-decryption/plan.md)
- [Original reverse-direction plan](future/ds-to-snes-plan.md)
- [Architecture phases](future/phases-and-architecture.md)
- [Architecture addendum](future/architecture-addendum.md)
- [Future task board](../plans/task-board-future.yaml)

Reverse conversion already has a limited write path; its placement under
`future/` in historical documents does not mean it is still a stub. Multi-game
expansion remains deferred.

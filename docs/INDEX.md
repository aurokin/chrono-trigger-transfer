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
- [Partial round-trip invariants](implementation/roundtrip-invariants.md)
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

- [Converted gameplay validation](implementation/converted-gameplay-validation.md):
  bounded Cathedral checkpoint experiment, observed stages, and remaining checks.
- [Character fidelity validation](implementation/character-fidelity-validation.md):
  current EXP, level-growth, base/effective HP, combat stats, and inventory evidence.

- [Runtime mapping corrections](implementation/runtime-mapping-corrections.md):
  current HP/MP/level, accuracy/evasion, and equipment evidence.
- [Runtime validation](implementation/retroarch-runtime-validation.md)
- [Real-save validation](implementation/real-save-validation.md)
- [Historical status-block validation](implementation/status-block-validation.md):
  superseded interpretations retained for provenance.
- [Cathedral checkpoint validation](implementation/cathedral-checkpoint-validation.md):
  guarded profile round trip through original pre-event DS and SNES templates.
- [Repeated inventory transport validation](implementation/repeatable-transport-validation.md):
  earned/purchased items, normal consumption, and repeat-transfer persistence.
- [Rescue progression evidence](implementation/rescue-progression-evidence.md):
  opt-in post-farewell rescue profiles, independent DS control, and bounded ownership.
- [Rescue transport validation](../data/rescue_transport_validation.json):
  11 offline cases, immediate save/reload and castle/Marle/battle acceptance in both
  directions; current converted Cathedral revisit status.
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

## Research methods and deferred work

- [Controlled research methods](implementation/reverse-engineering-plan.md)
- [Field-family evidence scoreboard](implementation/reverse-engineering-scoreboard.md)
- [Historical non-manual research pass](implementation/non-manual-research-pass.md)
- [Steam decryption research plan](research/steam-save-decryption/plan.md)
- [Scope and goals](overview/scope-and-goals.md)
- [Deferred extensions](future/phases-and-architecture.md)

Duplicate phase plans and the second architecture task board were removed.
Their implemented contracts remain in the operator guide, mapping matrix,
implementation plan, and active task board; unique evidence and experiment
methods remain in the research notes. Multi-game expansion stays deferred.

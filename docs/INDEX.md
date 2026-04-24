# Documentation Index

## Layer 0: Start Here

- [README.md](/home/auro/code/chrono_trigger_transfer/README.md) for scope, repo map, and operating rules.
- [../plans/task-board.yaml](/home/auro/code/chrono_trigger_transfer/plans/task-board.yaml) for the current implementation sequence.

## Layer 1: MVP Decisions

- [overview/scope-and-goals.md](/home/auro/code/chrono_trigger_transfer/docs/overview/scope-and-goals.md)
- [overview/conversion-strategy.md](/home/auro/code/chrono_trigger_transfer/docs/overview/conversion-strategy.md)
- [overview/mapping-matrix.md](/home/auro/code/chrono_trigger_transfer/docs/overview/mapping-matrix.md)

Stop after Layer 1 if the task is high-level planning, repo setup, or architecture scaffolding.

## Layer 2: Implementation Contracts

- [implementation/implementation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/implementation-plan.md)
- [implementation/test-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/test-plan.md)
- [implementation/mismatch-policy.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/mismatch-policy.md)
- [implementation/operator-guide.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/operator-guide.md)
- [implementation/fixture-provenance.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/fixture-provenance.md)
- [implementation/inventory-merge-design.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/inventory-merge-design.md)
- [implementation/next-phase-program.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/next-phase-program.md)
- [implementation/reverse-engineering-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/reverse-engineering-plan.md)
- [implementation/reverse-engineering-scoreboard.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/reverse-engineering-scoreboard.md)
- [implementation/archive-corpus-summary.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/archive-corpus-summary.md)
- [implementation/non-manual-research-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/non-manual-research-pass.md)
- [implementation/reverse-representability.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/reverse-representability.md)
- [implementation/playable-migration-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/playable-migration-plan.md)
- [implementation/template-catalog.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/template-catalog.md)
- [implementation/template-selection-and-playable-validation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/template-selection-and-playable-validation-plan.md)
- [implementation/retroarch-runtime-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/retroarch-runtime-validation.md)
- [implementation/open-questions-and-experiments.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/open-questions-and-experiments.md)
- [implementation/status-mp-archive-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-mp-archive-pass.md)
- [implementation/status-exp-archive-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-exp-archive-pass.md)
- [implementation/progress-map-vs-story-controlled-fixture.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-map-vs-story-controlled-fixture.md)
- [implementation/progress-map-vs-story-archive-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-map-vs-story-archive-pass.md)
- [implementation/real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md)
- [implementation/status-block-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-block-validation.md)
- [implementation/progress-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-validation.md)
- [schemas/chrono-trigger-ir.schema.json](/home/auro/code/chrono_trigger_transfer/schemas/chrono-trigger-ir.schema.json)
- [schemas/conversion-plan.schema.json](/home/auro/code/chrono_trigger_transfer/schemas/conversion-plan.schema.json)

Read Layer 2 before implementing adapters, planners, writers, reports, or CLI behavior.
When reading report-related docs, treat `outcome_summary` as the operator-facing
result and use the lower-level planner arrays only when you need diagnostics.

## Research Streams

- [research/README.md](/home/auro/code/chrono_trigger_transfer/docs/research/README.md)
- [research/nds-rom-analysis.md](/home/auro/code/chrono_trigger_transfer/docs/research/nds-rom-analysis.md)
- [research/snes-rom-cross-ref.md](/home/auro/code/chrono_trigger_transfer/docs/research/snes-rom-cross-ref.md)
- [research/statistical-corpus.md](/home/auro/code/chrono_trigger_transfer/docs/research/statistical-corpus.md)
- [research/action-replay-codes.md](/home/auro/code/chrono_trigger_transfer/docs/research/action-replay-codes.md)
- [research/ds-runtime-ram-crosswalk.md](/home/auro/code/chrono_trigger_transfer/docs/research/ds-runtime-ram-crosswalk.md)
- [research/ds-steam-gate-alignment.md](/home/auro/code/chrono_trigger_transfer/docs/research/ds-steam-gate-alignment.md)
- [research/steam-save-decryption/README.md](/home/auro/code/chrono_trigger_transfer/docs/research/steam-save-decryption/README.md)
- [research/steam-save-decryption/plan.md](/home/auro/code/chrono_trigger_transfer/docs/research/steam-save-decryption/plan.md)

Research docs are evidence, not contract. Findings only enter Layer 2 or the
`data/` truth set through the existing promotion gate.

## Layer 3: Deep Reference

- [reference/research-summary.md](/home/auro/code/chrono_trigger_transfer/docs/reference/research-summary.md)
- [reference/file-format-snes.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-snes.md)
- [reference/file-format-ds.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-ds.md)
- [reference/canonical-ir.md](/home/auro/code/chrono_trigger_transfer/docs/reference/canonical-ir.md)
- [appendices/](/home/auro/code/chrono_trigger_transfer/docs/appendices)
- [data/](/home/auro/code/chrono_trigger_transfer/data)
  especially `progression_band_model.json` and `portability_matrix.json`

Use Layer 3 only when touching a specific field family, offset range, checksum rule, or encoding detail.

## Layer 4: Future Work

- [future/phases-and-architecture.md](/home/auro/code/chrono_trigger_transfer/docs/future/phases-and-architecture.md)
- [future/ds-to-snes-plan.md](/home/auro/code/chrono_trigger_transfer/docs/future/ds-to-snes-plan.md)
- [future/architecture-addendum.md](/home/auro/code/chrono_trigger_transfer/docs/future/architecture-addendum.md)
- [../plans/task-board-future.yaml](/home/auro/code/chrono_trigger_transfer/plans/task-board-future.yaml)

Ignore Layer 4 unless the task expands beyond the shipping SNES -> DS MVP.

# Chrono Trigger Save Conversion Spec

## Current Target

- Active delivery target: Chrono Trigger SNES -> Chrono Trigger DS.
- Preferred implementation mode: patch one DS slot inside a known-good template, then recompute only that slot checksum.
- Reverse work and multi-game support stay scaffolded, not enabled by default.

## Current Progress

- Implemented: core contracts/registry scaffold, SNES raw save adapter, and the direction-neutral Chrono Trigger IR.
- Validated locally with `uv run pytest -q`, `uv run basedpyright`, and `uv run ruff check src tests`.
- Next planned work: DS raw adapter, `.dsv` wrapper support, planners, and writer/orchestration flow.

## Progressive Read Order

1. Read [docs/INDEX.md](/home/auro/code/chrono_trigger_transfer/docs/INDEX.md).
2. Read [docs/overview/conversion-strategy.md](/home/auro/code/chrono_trigger_transfer/docs/overview/conversion-strategy.md), [docs/overview/mapping-matrix.md](/home/auro/code/chrono_trigger_transfer/docs/overview/mapping-matrix.md), and [plans/task-board.yaml](/home/auro/code/chrono_trigger_transfer/plans/task-board.yaml).
3. Read [docs/implementation/implementation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/implementation-plan.md), [docs/implementation/test-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/test-plan.md), and [docs/implementation/mismatch-policy.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/mismatch-policy.md) before changing architecture or write behavior.
4. Read format references only when touching that layer: [docs/reference/file-format-snes.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-snes.md), [docs/reference/file-format-ds.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-ds.md), [docs/reference/canonical-ir.md](/home/auro/code/chrono_trigger_transfer/docs/reference/canonical-ir.md).
5. Read [docs/future/](/home/auro/code/chrono_trigger_transfer/docs/future) only for DS -> SNES or multi-game expansion.

## Repository Layout

- `docs/overview/`: scope, current conversion strategy, and what is intentionally in or out.
- `docs/implementation/`: repo shape, planner/writer rules, test strategy, mismatch policy, and open implementation questions.
- `docs/reference/`: deep format notes, research summary, canonical IR, and source register.
- `docs/future/`: reverse-direction and multi-game architecture notes.
- `docs/appendices/`: name encoding and pseudocode details.
- `plans/`: machine-readable task boards.
- `schemas/`: machine-readable contracts for IR, plans, policy, reports, and decisions.
- `data/`: confirmed offsets and example decision payloads.

## Operating Rules

- Treat unconfirmed or partially mapped fields as unknown, not zero/default.
- Keep parser, planner, writer, and wrapper logic separate.
- Writers may apply only explicit plan writes.
- Use capability profiles and mismatch policy instead of ad hoc target checks.
- Preserve opaque bytes unless the spec explicitly grants write ownership.

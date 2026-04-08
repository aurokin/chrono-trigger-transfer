# Agent Instructions

## Project State

- Spec-only repository; no package manager, build, or test runner exists yet.
- Active shipping direction: Chrono Trigger SNES -> DS.
- Preferred write mode: template-first patching of one DS slot.
- Keep DS -> SNES and multi-game support scaffolded, not enabled by default.

## First Read

- [README.md](/home/auro/code/chrono_trigger_transfer/README.md)
- [docs/INDEX.md](/home/auro/code/chrono_trigger_transfer/docs/INDEX.md)
- [docs/overview/conversion-strategy.md](/home/auro/code/chrono_trigger_transfer/docs/overview/conversion-strategy.md)
- [docs/overview/mapping-matrix.md](/home/auro/code/chrono_trigger_transfer/docs/overview/mapping-matrix.md)
- [plans/task-board.yaml](/home/auro/code/chrono_trigger_transfer/plans/task-board.yaml)

## Read On Demand

- Format details: [docs/reference/file-format-snes.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-snes.md), [docs/reference/file-format-ds.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-ds.md)
- Data model: [docs/reference/canonical-ir.md](/home/auro/code/chrono_trigger_transfer/docs/reference/canonical-ir.md), [schemas/](/home/auro/code/chrono_trigger_transfer/schemas)
- Implementation contracts: [docs/implementation/implementation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/implementation-plan.md), [docs/implementation/test-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/test-plan.md), [docs/implementation/mismatch-policy.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/mismatch-policy.md)
- Future-only work: [docs/future/](/home/auro/code/chrono_trigger_transfer/docs/future)

## Working Rules

- Treat unconfirmed fields as unknown.
- Preserve opaque bytes unless a planner and capability profile explicitly own the write.
- Keep adapters, planners, writers, and direction orchestration separate.
- Apply only explicit conversion-plan writes.
- Use `schemas/` and `data/` as the machine-readable source of truth when possible.

## Useful Commands

- Search paths/text: `rg "pattern" .`
- Inspect repo shape: `find . -maxdepth 3 | sort`
- Review current changes: `git status --short`

# Chrono Trigger Save Conversion Spec

## Current Target

- Active delivery target: Chrono Trigger SNES -> Chrono Trigger DS.
- Preferred implementation mode: patch one DS slot inside a known-good template, then recompute only that slot checksum.
- Reverse work and multi-game support stay scaffolded, not enabled by default.

## Current Progress

- Implemented: core contracts/registry scaffold, SNES raw save adapter, DS raw save adapter, DeSmuME `.dsv` wrapper adapter, the direction-neutral Chrono Trigger IR, the first safe field-planner bundle with target capability profiles, the safe DS target-slot patch writer, the mismatch/loss decision plumbing that planners and reports depend on, and the first real SNES -> DS conversion CLI path.
- Validated locally with `uv run pytest -q`, `uv run basedpyright`, and `uv run ruff check src tests`.
- DS adapter work now covers raw `.sav` parsing, IR extraction, real-save validation notes, and `.dsv` unwrap/rewrap support.
- CT-005 is now in place: names and resources can emit explicit DS slot writes under `chrono_trigger.ds.safe_v1`, while party, characters, inventory, and progress stay blocked until their DS mappings are verified.
- CT-006 is now in place: the DS slot writer patches exactly one target slot, applies only explicit plan writes, recomputes only that slot checksum, and preserves all other bytes including non-target slots, DS header bytes, and unknown tail bytes.
- CT-005A is now in place: policy-aware plan resolution, decisions-file loading, reusable CLI decision parsing helpers for future conversion commands, prompt-bundle derivation, sidecar manifest scaffolding, and report construction from resolved plans.
- CT-007 is now in place: `ct-convert snes-to-ds` can parse one SNES slot, normalize a raw or `.dsv` DS template, build and resolve the conversion plan, dry-run the plan as JSON, apply the DS writer, rewrap `.dsv` output when needed, and emit a machine-readable report file.
- CT-008 is now in place: byte-diff and regression coverage proves non-target bytes remain unchanged across raw and wrapped conversion outputs, known owned fields re-parse correctly after writes, and wrapper/ambiguity edge cases are covered end to end.
- Stable DS comparison workflow:
  `uv run ct-convert inspect-ds-raw <path>`,
  `uv run ct-convert snapshot-ds-raw <path>`,
  `uv run ct-convert compare-ds-raw before.sav after.sav`
- The read-only DS research CLI still exists alongside the shipping conversion path. Conversion-policy flags now belong to the `snes-to-ds` subcommand rather than the top-level parser.
- Heuristic reverse-engineering hints are kept under the `exploration` section in DS JSON output. They are useful for fixture triage, not confirmed save semantics.
- Provisional decoded fields can still appear outside `exploration`; use the paired `confidence` values when interpreting names or party output from DS inspection reports.
- One contaminated-but-useful real-save party-order pair now corroborates DS party IDs `0 = Crono`, `2 = Lucca`, and `4 = Frog`; the rest of the DS roster remains unverified.
- DS real-save validation is now documented in [docs/implementation/real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md), and the remaining unresolved DS semantics are explicitly deferred to later tickets.
- Public SNES raw fixture archives are now available for regression hardening, so SNES-side parser and preservation coverage can improve in parallel with the DS work.
- Public DS save sample candidates have been identified on GameFAQs and The Tech Game, but no reusable repo-embedded DS fixture was found in the inspected GitHub codebases.
- Next planned work: controlled-fixture work to unlock more DS field ownership, starting with CT-009 party verification; DS save-file hunting remains the main evidence gap for later DS mapping tickets.

## Progressive Read Order

1. Read [docs/INDEX.md](/home/auro/code/chrono_trigger_transfer/docs/INDEX.md).
2. Read [docs/overview/conversion-strategy.md](/home/auro/code/chrono_trigger_transfer/docs/overview/conversion-strategy.md), [docs/overview/mapping-matrix.md](/home/auro/code/chrono_trigger_transfer/docs/overview/mapping-matrix.md), and [plans/task-board.yaml](/home/auro/code/chrono_trigger_transfer/plans/task-board.yaml).
3. Read [docs/implementation/implementation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/implementation-plan.md), [docs/implementation/test-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/test-plan.md), [docs/implementation/mismatch-policy.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/mismatch-policy.md), and [docs/implementation/real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md) before changing architecture or write behavior.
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

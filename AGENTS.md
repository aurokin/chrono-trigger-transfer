# Agent Instructions

## Project State

- Python package managed with `uv`; CLI entry point is `ct-convert`.
- Goal: faithful Chrono Trigger SNES <-> DS transport; both directions currently transfer partial state.
- Patch only one selected slot in a target template; preserve unowned bytes.
- Both directions transfer confirmed characters, guarded tech state, inventory, names, resources, and time; default party writes only reorder the same active members.
- The `*.default` profiles preserve the template's story/location progression and party availability.
- The default profiles are the campaign profiles (`chrono_trigger.{ds,snes}.campaign`, `planners/campaign_story.py`); story progress travels through them: world saves and save-point field saves through counter `D6`, validated on the sample corpus (`data/sample_corpus.json`). The per-step story-history/crossing profiles were retired on 2026-10-17. Other experimental profiles own recorded families only; see `docs/overview/mapping-matrix.md`.
- Milestones and the definition of done are in `plans/project-completion.md`.
- Keep multi-game support out of scope.

## First Read

- `plans/process.md` (how work is done and validated; binding for runtime work)
- `plans/handoff.md`
- `plans/project-completion.md`
- `README.md`
- `docs/INDEX.md`
- `docs/overview/project-status.md`
- `docs/overview/roadmap.md`

## Read On Demand

- Architecture and ownership: `docs/overview/conversion-strategy.md`, `docs/overview/mapping-matrix.md`
- Runtime evidence and completed protocols: `docs/implementation/evidence-guide.md`
- Format details: `docs/reference/file-format-snes.md`, `docs/reference/file-format-ds.md`
- Data model: `docs/reference/canonical-ir.md`, `schemas/`
- Implementation contracts: `docs/implementation/implementation-plan.md`, `docs/implementation/test-plan.md`, `docs/implementation/mismatch-policy.md`
- Future-only work: `docs/future/`

## Local Data Boundary

- Never commit or stage raw saves, ROMs, emulator states, extracted ROM binaries, tool binaries, or cloned reference repos.
- Keep those payloads under ignored `local-data/` subtrees only.
- Commit only the map: scaffold READMEs, `.gitignore` rules, schemas, hashes, provenance metadata, curated docs, and non-infringing derived findings.
- Before staging local-data changes, run `git status --short --ignored` and confirm payloads remain `!!`.

## Working Rules

- Treat unconfirmed fields as unknown.
- Preserve opaque bytes unless a planner and capability profile explicitly own the write.
- Keep adapters, planners, writers, and direction orchestration separate.
- Apply only explicit conversion-plan writes.
- Use `schemas/` and `data/` as the machine-readable source of truth when possible.

## Process Rules

- Follow `plans/process.md`: T0 checks on every commit; T1/T2 before runtime play; T3 gameplay only for a written question, time-boxed to 2 hours.
- Do not hand-play the campaign or narrate battles. Evidence per milestone is one page of Markdown plus JSON in `data/`.
- Overwrite `plans/handoff.md` (under 80 lines) at the end of a session; do not add dated handoffs.
- Work on master or same-day branches; push master at session end. Close emulator processes when done.

## Useful Commands

- Search paths/text: `rg "pattern" .`
- Inspect repo shape: `find . -maxdepth 3 | sort`
- Review current changes: `git status --short`
- Lint: `uv run ruff check src tests docs`
- Typecheck: `uv run basedpyright`
- Complexity: `uv run xenon --max-absolute C --max-modules B --max-average A src tests`
- Test: `uv run pytest -q` (private-save tests read `local-data/` or `SAVECONV_LOCAL_DATA`; check coverage with `SAVECONV_LOCAL_DATA=/nonexistent` too)
- Runtime sessions: `uv run python -m saveconv.games.chrono_trigger.runtime_cli --help`; see `docs/implementation/runtime-harness.md`

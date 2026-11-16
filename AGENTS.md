# Agent Instructions

## Project State

- Python package managed with `uv`; CLI entry point is `ct-convert`.
- Goal: faithful Chrono Trigger SNES <-> DS continuation of the shared campaign, in both directions.
- Patch only one selected slot in a target template; preserve unowned bytes.
- The default profiles are the campaign profiles (`chrono_trigger.{ds,snes}.campaign`, `planners/campaign_story.py`). They carry the source's whole story state with the player state: world saves and save-point field saves through counter `D6`, validated on the sample corpus (`data/sample_corpus.json`).
- The `*.default` profiles keep the template's story, location and party availability and move player state only; their party writes only reorder the same active members.
- Only campaign and `*.default` profiles ship for SNES/DS. Conservative, source-inventory and fingerprint-bound experiments were retired on 2026-11-15; per-step story profiles on 2026-10-17. Steam profiles are separate.
- Milestones and the definition of done are in `plans/project-completion.md`; M1–M36 are closed (M29 cross-platform CI passed on Linux, macOS and Windows Oct 25); M37–M39 and M41 are closed, M40 remains open, and 1.1.0 is released.
- Keep multi-game support out of scope.

## First Read

- `plans/process.md` (how work is done and validated; binding)
- `plans/handoff.md`
- `plans/project-completion.md`
- `README.md`
- `docs/INDEX.md`

## Read On Demand

- Status and architecture: `docs/overview/project-status.md`, `docs/overview/conversion-strategy.md`, `docs/overview/mapping-matrix.md`
- Playing the game: `docs/implementation/playthrough-guide.md`, `docs/implementation/runtime-harness.md`
- Evidence records: `docs/implementation/evidence-guide.md`
- Format details: `docs/reference/file-format-snes.md`, `docs/reference/file-format-ds.md`
- Data model: `docs/reference/canonical-ir.md`, `schemas/`
- Implementation contracts: `docs/implementation/implementation-plan.md`, `docs/implementation/test-plan.md`, `docs/implementation/mismatch-policy.md`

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
- Inputs: the converter reads save files, plus the user's own Steam `Chrono Trigger.exe` at run time to derive the save cipher tables (no key material ships). Research may analyze anything the user owns: ROMs, the executable, the Steam game's data files, saves. Printing, logging or sending this to model providers during analysis is fine. The boundary is publication (user decision, Oct 27, 2026): never commit, push, ship or publish material the user does not own (ROM/executable/game-file bytes, key material, raw saves); keep it under ignored `local-data/`.

## Process Rules

- Follow `plans/process.md`. Run the T0 checks below before every commit.
- Gameplay (T3) is ordinary evidence: play any part of the game, battles included, from a written question in `plans/playthroughs.md`. Runtime sessions are evidence and are never deleted.
- Evidence per milestone is one page of Markdown plus JSON in `data/`.
- Overwrite `plans/handoff.md` (under 80 lines) at the end of a session; do not add dated handoffs.
- Work on master or same-day branches; push master at session end. Close emulator processes when done.

## Useful Commands

- Search paths/text: `rg "pattern" .`
- Review current changes: `git status --short`
- T0: `make check` (runs `scripts/check.sh`).
- Leak scan: `python scripts/leak_scan.py` (also accepts `--rev A..B` or `--path DIR`).
- Lint: `uv run ruff check src tests docs`
- Typecheck: `uv run basedpyright`
- Complexity: `uv run xenon --max-absolute C --max-modules B --max-average A src tests`
- Test: `uv run pytest -q` (private-save tests read `local-data/` or `SAVECONV_LOCAL_DATA`; check coverage with `SAVECONV_LOCAL_DATA=/nonexistent` too)
- GitHub CI is manual-only; these checks run locally.
- Runtime sessions: `uv run python -m saveconv.games.chrono_trigger.runtime_cli --help`; see `docs/implementation/runtime-harness.md`

Evidence inspection tools: `uv run python -m saveconv.research_cli --help`
(inspection, snapshots, comparisons and fixture manifests). These are separate
from the player conversion command. Runtime sessions continue to use
`uv run python -m saveconv.games.chrono_trigger.runtime_cli`.

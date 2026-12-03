# Agent Instructions

## Project State

- Python package managed with `uv`; player command: `ct-convert SOURCE DESTINATION [options]` (no subcommand).
- Goal: faithful Chrono Trigger SNES <-> DS continuation of the shared campaign in both directions; bounded DS <-> Steam uses the same command with the owner's pinned `--steam-exe`.
- Two SNES/DS modes: carry the whole playthrough (default campaign profiles, `planners/campaign_story.py`), or `--keep-destination-story` (internal `*.default` profiles). Both replace shared ordinary inventory exactly; keep-story retains destination keys, location and party availability and only reorders the same active members.
- Patch one selected destination slot; preserve unowned bytes. Optional `--unlock-new-game-plus` also owns the file-level title gate/checksum.
- World/save-point saves through counter `D6` are covered by the corpus (`data/sample_corpus.json`); DS-only-area campaign sources refuse. Shared battle/message settings travel; platform-only settings stay destination-owned.
- Restoration files use `<output>.restoration.json`; `--restoration-file` selects one explicitly, `--no-restoration-file` disables IO, `--preview` writes no files and `--report` writes the shared result JSON on real runs.
- Research/inspection lives in `python -m saveconv.research_cli`, separate from the player command. Removed command names survive only in historical evidence.
- Only campaign and `*.default` profiles ship for SNES/DS; obsolete experiments were retired November 15, 2026. Steam profiles are separate.
- Milestones: M1–M49 closed (M40 on December 3, 2026; Steam Deck untested). 1.3.0 is released (tag `v1.3.0`, December 3, 2026, CI on three systems) and the live page runs it. See `plans/project-completion.md` for the lead-maintained checklist.
- Release qualification has 944 cases; require `passed` and `complete`, not merely exit 0. Windows evidence is CI plus one session on a real PC (`docs/implementation/m40-windows-cloud-validation.md`); no real hardware or other emulators qualified.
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
- Work on main or same-day branches; push main at session end. The default branch was renamed from `master` on December 3, 2026; older records still say master. Close emulator processes when done.

## Useful Commands

- Search paths/text with `rg`; list files with `rg --files`.
- Player help: `uv run ct-convert --help`
- Review current changes: `git status --short`
- T0: `scripts/check.sh`.
- Leak scan: `uv run python scripts/leak_scan.py` (also accepts `--rev A..B` or `--path DIR`).
- Lint: `uv run ruff check src tests docs`
- Typecheck: `uv run basedpyright`
- Complexity: `uv run xenon --max-absolute C --max-modules B --max-average A src tests`
- Test: `uv run pytest -q` (private-save tests read `local-data/` or `SAVECONV_LOCAL_DATA`; check coverage with `SAVECONV_LOCAL_DATA=/nonexistent` too)
- Release qualification: `uv run python -m saveconv.games.chrono_trigger.release_check --help`; pass `--local-data` for private payloads and `--output` under scratch.
- GitHub CI is manual-only; these checks run locally.
- Runtime sessions: `uv run python -m saveconv.games.chrono_trigger.runtime_cli --help`; see `docs/implementation/runtime-harness.md`

Evidence inspection tools: `uv run python -m saveconv.research_cli --help`
(inspection, snapshots, comparisons and fixture manifests). These are separate
from the player conversion command. Runtime sessions continue to use
`uv run python -m saveconv.games.chrono_trigger.runtime_cli`.

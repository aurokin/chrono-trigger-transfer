# Agent Instructions

## Project State

- Python package managed with `uv`; CLI entry point is `ct-convert`.
- Goal: faithful Chrono Trigger SNES <-> DS transport; both directions currently transfer partial state.
- Patch only one selected slot in a target template; preserve unowned bytes.
- Both directions transfer confirmed characters, guarded tech state, inventory, names, resources, and time; default party writes only reorder the same active members.
- Default profiles preserve story/location progression and party availability.
- Experimental profiles own only recorded Cathedral/rescue, cat/candy, Silver Points or household families, or admitted story-history bits on a sidecar-backed return; the story-crossing profiles also carry one window, labelled 3b, with story masks per band: the 2300 A.D. band (stage-2a Bike Key boundary: counter, Arris Dome bits, Bike Key, location; stage-2b Robo's join: counter 0x3C, Proto Dome and race bits, recorded roster, joined mask, DS join bytes) and the band from the End of Time to Zombor (stage-3a Spekkio's grant at the End of Time save point, counter 0x4C -> 0x4D with the tech unit; stage-2d Medina-to-Zombor world saves at 0x4E to 0x5A across the 1000 -> 600 A.D. era change; the stage-2e return from the save point at 0x4D to a 1000 A.D. world save, with the latch 0x1CF and DS world mode bytes); a source and template on the save point keep the template's location. Stage 3b adds the unplayed arrive hop from a 2300 A.D. world save at 0x3C to the End of Time save point at 0x4C (Factory and arrival bits, the source's location and End of Time roster, latch 0x1CF = 80, DS world copies, mode bytes and 0x2138) and, on that hop only, the Factory chests a native save holds (change S3); see `docs/overview/mapping-matrix.md`.
- Keep multi-game support out of scope.

## First Read

- `README.md`
- `docs/INDEX.md`
- `docs/overview/project-status.md`
- `docs/overview/roadmap.md`
- `plans/task-board.yaml`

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

## Useful Commands

- Search paths/text: `rg "pattern" .`
- Inspect repo shape: `find . -maxdepth 3 | sort`
- Review current changes: `git status --short`
- Lint: `uv run ruff check src tests docs`
- Typecheck: `uv run basedpyright`
- Complexity: `uv run xenon --max-absolute C --max-modules B --max-average A src tests`
- Test: `uv run pytest -q`
- Runtime sessions: `uv run python -m saveconv.games.chrono_trigger.runtime_cli --help`; see `docs/implementation/runtime-harness.md`

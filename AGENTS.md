# Agent Instructions

## Project State

- Python package managed with `uv`; CLI entry point is `ct-convert`.
- Goal: faithful Chrono Trigger SNES <-> DS transport; both directions currently transfer partial state.
- Patch only one selected slot in a target template; preserve unowned bytes.
- Both directions transfer confirmed characters, guarded tech state, inventory, names, resources, and time; default party writes only reorder the same active members.
- Default profiles preserve story/location progression and party availability.
- Experimental profiles own only recorded Cathedral/rescue, cat/candy, Silver Points or household families, or admitted story-history bits on a sidecar-backed return; the story-crossing profiles also carry the stage-2a Bike Key boundary (counter, Arris Dome bits, Bike Key, location) inside the 2300 A.D. window, the stage-2b Robo's join in that window (counter 0x3C, Proto Dome and race bits, recorded roster, joined mask, DS join bytes), and the stage-2e window, which merges the stage-3a End of Time save point (Spekkio's grant, counter 0x4C -> 0x4D, 0x0E1&02 and the tech unit with magic access; a source on the save point keeps the template's location) with the stage-2d Medina-to-Zombor world saves (the stage-2c Heckran-to-Zombor window extended down to Medina at counter 0x4E: counter, Heckran Cave entry, vortex, Truce Canyon pillar, Jerky chain and Zenan Bridge bits, location across the 1000 -> 600 A.D. era change; no key or magic access) and adds an unplayed return from the save point at 0x4D to a 1000 A.D. world save at 0x4E/0x51 (Medina arrival bits, the source's location, the save-point latch 0x1CF and DS world mode bytes); see `docs/overview/mapping-matrix.md`.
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

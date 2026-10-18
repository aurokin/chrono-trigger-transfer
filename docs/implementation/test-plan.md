# Test plan

Both directions implement partial transport into a selected target slot. Tests
must prove their declared writes and preservation boundaries. Passing unit tests,
coverage and static checks does not establish successful gameplay continuation.
The [mapping matrix](../overview/mapping-matrix.md) defines current ownership;
[campaign acceptance](../../plans/archive/campaign-transport.md) tracks the missing proof.

## Repository checks

Run these checks locally from the repository root before every commit. The GitHub
workflow is disabled and manual-only, to save Actions minutes:

```sh
uv run ruff check src tests docs
uv run basedpyright
uv run xenon --max-absolute C --max-modules B --max-average A src tests
uv run pytest -q
```

The suite requires 100% statement and branch coverage. Add tests for meaningful
behavior and plausible regressions, rather than to inflate counts. Broad pipeline
tests can use focused assertion helpers, but must retain their end-to-end call
paths and checks on bytes outside the owned regions.

The manual workflow (`.github/workflows/ci.yml`) also builds and installs the wheel
and runs the suite on Linux, macOS and Windows. Windows skips the POSIX-only RetroArch harness tests (see
`tests/conftest.py`) and so runs without the coverage gate. Keep parametrized test
IDs short: pytest exports each node ID as an environment variable, which Windows
caps at 32767 characters, so parametrize whole saves with explicit `ids`.

`tests/test_corrupted_inputs.py` holds the property tests for damaged input: each
conversion, inspect call or CLI run must refuse with `SaveconvError` (exit 2 and
one `error:` line at the CLI) or write only the target slot with a valid checksum
and a schema-valid plan. The default Hypothesis profile is small and
derandomized; `uv run pytest --no-cov --hypothesis-profile=deep
tests/test_corrupted_inputs.py` runs a longer random search.

## Contracts to preserve

| Layer | Required behavior | Tests |
|---|---|---|
| Adapters | Validate formats/checksums and selected slots; extract confirmed fields with confidence; retain opaque state | `tests/games/chrono_trigger/adapters/` |
| Core plans and reports | Preserve plan order, stable decisions, mismatch classifications and schema-compatible report output | `tests/core/`, `tests/test_contracts.py` |
| Planners | Emit explicit writes only when the profile, source confidence and coupled-state guards permit them | `tests/games/chrono_trigger/planners/` |
| Writers | Apply only planned writes and required checksum changes to the selected slot | `tests/games/chrono_trigger/writers/` |
| Directions | Exercise both complete pipelines, rejection paths, partial round trips and repeated transport | `tests/games/chrono_trigger/directions/` |
| CLI | Validate files/options, preserve inputs, report decisions, write/discover/bind restoration sidecars, reject unsupported sidecar requirements, and recover handled output failures | `tests/test_cli*.py` |

In particular:

- Default party writes only reorder the same active members, retaining inactive
  positions and opaque bytes. Membership changes require explicit checkpoint
  ownership and the associated guards.
- Default progression preserves story, map and position. Experimental checkpoints
  reject changed fingerprint-bound state or incomplete coupled character,
  inventory, equipment, name, resource and tech writes.
- Inventory expectations distinguish default template merging from opt-in
  source-exact ordinary inventory. Repeated transport must not resurrect consumed
  items. Template keys remain preserved.
- Tech masks, TP, magic access and loadout guards stay coupled. Unknown fields
  must not gain writes merely because adjacent fields are understood.
- Reverse names preserve the target on unrepresentable text and report the loss;
  they are not silently truncated. Supported width normalization is reported.
  Numeric saturation reports original and written values.
- Disabled or blocked field groups retain template bytes. Error-level rejection
  produces no partial output. Strict/loss policies reject before writer mutation.
- DS headers, unselected slots, unknown selected-slot bytes, tails and `.dsv`
  wrapper content remain preserved. Round trips check semantic values as well
  as bytes outside the independently declared allowed ranges.

Use the actual [report schema](../../schemas/conversion-report.schema.json) and
contract fixtures instead of copying a simplified report example into this plan.
Failures should identify the relevant input, plan field, offset, expected value
and observed value so parser, planner and writer errors can be distinguished.

## Fixtures and evidence

Construct synthetic fixtures in test code. Raw saves, ROMs, emulator states,
extracted binaries, screenshots and capture payloads remain under ignored
`local-data/`; never stage them as golden fixtures. Commit only curated hashes,
provenance, schemas and derived expectations. Keep original evidence immutable
and write new reports to separate paths.

The [offline reload checker](runtime-reload-validation.md) validates hashed saves
against captured runtime regions. The transport checker validates conversion
results against recorded fixture expectations. Neither operates an emulator or
proves capture origin, process freshness or gameplay success. Missing capture
bytes must not be reconstructed from a save.

## Gameplay acceptance

Follow the [isolated runtime protocol](retroarch-runtime-validation.md). For each
new supported checkpoint, record the native controls, conversion, independent
byte-boundary review, target gameplay action, normal game save and fresh-process
reload. Record both directions and the exact game/core/input versions.

A visible slot or successful load alone is insufficient. Exercise the relevant
party, inventory, combat, story or reward behavior; compare all captured bytes
and investigate differences. Keep fixture-specific observed differences separate
from exact equality, and do not promote them into blanket acceptance masks.

Current bounded results are linked from the [evidence guide](evidence-guide.md).
The recorded first-return/trial/parcel block is complete; remaining household,
broader character and later campaign acceptance stay on the
[task board](../../plans/task-board.yaml). No unit-test or emulator result
establishes arbitrary campaign transport.

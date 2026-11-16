> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Test plan

Tests must prove each conversion's declared writes and preservation boundaries.
Passing unit tests, coverage and static checks does not establish successful gameplay
continuation; the [process](../../plans/process.md) defines the other tiers (paired
differential, load smoke, gameplay). The [mapping matrix](../overview/mapping-matrix.md)
defines current ownership.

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

- `*.default` party writes only reorder the same active members, retaining inactive
  positions and opaque bytes. Membership changes require explicit checkpoint
  or campaign ownership and the associated guards.
- `*.default` progression preserves story, map and position. The campaign defaults
  carry the source's story, location, roster and keys. Experimental checkpoints
  reject changed fingerprint-bound state or incomplete coupled character,
  inventory, equipment, name, resource and tech writes.
- Inventory expectations distinguish forward `ds.default` template merging from
  source-exact ordinary inventory in the campaign and `source_inventory` profiles.
  Repeated transport must not resurrect consumed items. Template keys remain
  preserved unless campaign ownership carries the source's keys.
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

## Gameplay

Play converted saves with the [playthrough guide](playthrough-guide.md) and the
[runtime harness](runtime-harness.md); the [runtime validation record](retroarch-runtime-validation.md)
qualifies the emulator build. A played result records the source and template, the
conversion, what was played, a normal game save and a fresh-process reload, the
conversion back where the question asks for it, and the exact game, core and input
versions.

A visible slot or successful load alone is insufficient. Exercise the relevant
party, inventory, combat, story or reward behavior; compare captured bytes and
investigate differences. When something differs from the native game, play the native
source with the same inputs as a control. Keep fixture-specific observed differences
separate from exact equality, and do not promote them into blanket acceptance masks.

Results are recorded in `data/playthrough_results.json` and linked from the
[evidence guide](evidence-guide.md); remaining questions are in the
[milestones](../../plans/project-completion.md).

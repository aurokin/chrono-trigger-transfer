# Non-Manual Research Pass

This note records what the repo can still close without manual playtesting or
new save collection.

It folds together:

- archive-only CT-011 decisions,
- local reference-repo mining,
- codebase/tooling review,
- DS -> SNES dry-run readiness.

## What This Pass Closed

This pass is now implemented in the repo:

- `summarize-ds-compare-reports` aggregates saved compare reports,
- `index-fixture-corpus` inventories local save roots,
- `ds-to-snes-report` provides the first reverse dry-run/report-only CLI.

### CT-011 archive-only decisions

- MP is still `unknown`; the archive is exhausted for candidate hunting.
- EXP stays at `+0x1C` as the best candidate field, but it is now explicitly
  frozen as `preserve_target` for the current shipping scope.

Those decisions are recorded in:

- [status-mp-archive-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-mp-archive-pass.md)
- [status-exp-archive-pass.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-exp-archive-pass.md)

### Local reference-repo mining

The local reference repos were useful in four concrete ways:

- they corroborated DS slot structure and the `+0x28` visible-slot offset model,
- they corroborated fixed-width 10-byte Shift_JIS DS name/resource fields,
- they corroborated core SNES slot/checksum/name offsets already used by this repo,
- they confirmed that the current local references still do **not** expose a
  concrete DS MP or story/event field map.

The strongest DS-side corroboration came from:

- [SaveData.cs](/home/auro/code/chrono_trigger_transfer/local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/SaveData.cs:22)
- [General.cs](/home/auro/code/chrono_trigger_transfer/local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/General.cs:7)
- [Character.cs](/home/auro/code/chrono_trigger_transfer/local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/Character.cs:5)

The strongest SNES-side corroboration came from:

- [SramConstants.cs](/home/auro/code/chrono_trigger_transfer/local-data/references/EpochEditor/src/EpochEditor.SramUtilities/SramConstants.cs:8)
- [GameSlot.cs](/home/auro/code/chrono_trigger_transfer/local-data/references/EpochEditor/src/EpochEditor.SramUtilities/GameSlot.cs:23)

## Tooling Already In Place

The repo already has enough analysis plumbing to keep moving without new
fixtures:

- CLI analysis commands in [cli.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/cli.py)
- DS reverse-analysis helpers in [ds_analysis.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/ds_analysis.py)
- DS read-side reports in [ds.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/ds.py)
- fixture inventory helpers in [fixtures.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/core/fixtures.py)
- plan/report machinery in [conversion_plan.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/core/plans/conversion_plan.py) and [report.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/core/plans/report.py)

So the next non-manual work should reuse those hooks rather than inventing new
analysis surfaces.

## Best Remaining Non-Manual Work

### 1. Add corpus summarizers

Highest payoff:

- summarize recurring unknown local ranges across existing `compare-ds-raw`
  JSON outputs
- summarize recurring status/progress candidate regions across existing
  `inspect-ds-raw` and `snapshot-ds-raw` outputs

Why:

- this converts per-fixture reports into a corpus-level dashboard
- it reduces repeat manual inspection before every reverse-engineering pass

### 2. Add a fixture-corpus indexer

Use the existing fixture helpers to scan `local-data/` and report:

- what DS/SNES fixtures already exist
- which are checksum-valid
- which have inspect snapshots
- which belong to a controlled family

Why:

- it prevents duplicate save collection work
- it makes Phase 1 archive passes cheaper

### 3. Start DS -> SNES dry-run/report-only planning

The current codebase can support a write-free reverse slice now:

- build a reverse plan/report only,
- own only names, Epoch name, gold, save count, and active party,
- classify everything else as `blocked`, `lossy`, or `preserve_target`,
- do not emit SNES bytes yet.

This is the right next reverse deliverable because it improves honesty and
operator reporting without pretending the reverse writer exists yet.

## What Is Still Blocked On New Fixtures

These questions still need new evidence rather than more archive mining:

- `progress-map-vs-story`
- `status-mp`
- `names-padding`
- `party-region-metadata`

EXP only needs a new fixture if the team later decides it wants EXP ownership.
It is no longer a current critical-path research target.

## Recommended Order

1. corpus summarizer for existing compare outputs
2. fixture-corpus indexer / inventory command
3. reverse dry-run/report-only planner for the five-field DS -> SNES MVP
4. return to controlled fixtures for progression and MP

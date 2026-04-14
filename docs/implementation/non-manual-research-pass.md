# Non-Manual Research Pass

This note records what the repo can still close without manual playtesting or
new save collection.

It folds together:

- archive-only CT-011 decisions,
- local reference-repo mining,
- codebase/tooling review,
- DS -> SNES dry-run readiness.

The current corpus-level output from that work now lives in
[archive-corpus-summary.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/archive-corpus-summary.md).

## What This Pass Closed

This pass is now implemented in the repo:

- `summarize-ds-compare-reports` aggregates saved compare reports,
- `summarize-ds-inspection-reports` aggregates saved DS inspect/snapshot reports,
- `index-fixture-corpus` inventories local save roots,
- `ds-to-snes-report` provides the reverse dry-run/report-only CLI.

The current aggregate archive readout is now captured in
[archive-corpus-summary.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/archive-corpus-summary.md)
rather than being left as an implicit `local-data` exercise.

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

### 1. Refresh the corpus summary as the archive changes

Highest payoff now:

- rerun the fixture indexer and both DS summarizers when new archive artifacts land
- keep the repo-owned corpus summary current enough to guide fixture work

Why:

- the summarizers and indexer now exist
- the summary note is now the fastest way to re-check the current archive posture

### 2. Widen DS -> SNES beyond the current owned write surface

The current codebase now supports a minimal real reverse slice:

- own only names, Epoch name, gold, save count, active party, and play time,
- classify everything else as `blocked`, `lossy`, or `preserve_target`,
- keep everything else out of the reverse writer.

The reverse report boundary is now more explicit too: blocked character and
inventory ownership, plus lossy DS-only inventory/resources, are surfaced as
first-class diagnostics instead of only appearing in the high-level blocked
group list.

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

1. refresh the corpus summary when new archive artifacts land
2. widen reverse ownership only after the next semantic gaps are closed
3. return to controlled fixtures for progression and MP

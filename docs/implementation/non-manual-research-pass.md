# Historical Non-Manual Research Pass

This note preserves the earlier tooling and reference-source findings. It is
not an active roadmap. The [roadmap](../overview/roadmap.md) and
[task board](../../plans/task-board.yaml) track current work.

## Reusable tooling produced

- `summarize-ds-compare-reports` aggregates saved comparisons.
- `summarize-ds-inspection-reports` aggregates inspections.
- `index-fixture-corpus` inventories local save roots.
- `ds-to-snes-report` produces a report without writing a destination save.
  The separate `ds-to-snes` command now has a real template writer.

The original aggregate output is retained in
[archive corpus summary](archive-corpus-summary.md).

## Reference sources consulted

DS structure and visible names/resources were corroborated with:

- `local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/SaveData.cs` (ignored local provenance)
- `local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/General.cs` (ignored local provenance)
- `local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/Character.cs` (ignored local provenance)

SNES slot/checksum/name structure was corroborated with:

- `local-data/references/EpochEditor/src/EpochEditor.SramUtilities/SramConstants.cs` (ignored local provenance)
- `local-data/references/EpochEditor/src/EpochEditor.SramUtilities/GameSlot.cs` (ignored local provenance)

These local checkouts are evidence inputs, not distributable project payloads.

## Superseded conclusions

The old archive pass failed to locate MP because the map mislabeled max/current
MP as level/level-copy. Its EXP comparisons also grouped by that incorrect level
field. Preserve the original observations in the
[MP](status-mp-archive-pass.md) and [EXP](status-exp-archive-pass.md) notes, but use
[runtime corrections](runtime-mapping-corrections.md) for current interpretation.
The former claim that EXP was outside the critical path does not apply to
faithful transport: observed level/EXP mismatches survive in-game saving.

Existing analysis hooks remain useful: [CLI](../../src/saveconv/cli.py),
[DS analysis](../../src/saveconv/games/chrono_trigger/adapters/ds_analysis.py),
[fixture helpers](../../src/saveconv/core/fixtures.py), and
[report machinery](../../src/saveconv/core/plans/report.py).
Use them to test a named hypothesis rather than repeating an archive-wide sweep.

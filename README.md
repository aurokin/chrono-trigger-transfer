# Chrono Trigger Save Transport

Move a Chrono Trigger playthrough between SNES and Nintendo DS. The CLI converts
in both directions, but **complete playthrough transport is still unfinished**.
By default it continues the source playthrough: it patches one slot of a destination
save so that slot holds the source's story, location, party, key items and player state.
Keep originals; the inputs are never modified.

## Where the project stands

Confirmed character fields, guarded techniques, names, resources, time and shared
ordinary inventory have implemented transport. Recorded US save families also
have narrow opt-in Cathedral, rescue, cat/candy-history, Silver Points and
household profiles. Gameplay validation covers many character behaviors (growth,
techniques, equipment, the Silver Earring, a knocked-out member) on native
controls, both conversions and actual return trips, plus six-switch chains in
each starting direction.

The campaign profiles, `chrono_trigger.ds.campaign` and `chrono_trigger.snes.campaign`,
are the defaults since October 17, 2026. They carry the whole story state of a world or
save-point save across platforms, up to the final battle. They pass a paired
[differential](docs/implementation/campaign-differential-validation.md) against native
saves and automated load, save and reload checks at sampled points through `D6`; no
story event has yet been played after a conversion. To move player state into a
destination save while keeping *its* story, choose `chrono_trigger.ds.default` or
`chrono_trigger.snes.default`.

The campaign profiles replaced the per-step story profiles, retired on October 17, 2026.
Those had been played in game from the 2300 A.D. arrival through Robo's join, the
Factory, Spekkio's magic, Medina and Heckran's Cave to Zombor, in a
[nine-hop story chain](docs/implementation/story-chain-validation.md) and in
[Tata returns](docs/implementation/story-tata-transport-validation.md); every input they
were validated on converts under the campaign profiles. Their records remain as history.

Gameplay acceptance of campaign transport, several character behavior families and
independent release acceptance remain open. Passing file checks or loading a
save does not establish a faithful continuation.

- [Current status](docs/overview/project-status.md): what works, what was played, and what remains unverified.
- [Roadmap](docs/overview/roadmap.md): next work blocks and the gates for a trustworthy release.
- [Operator guide](docs/implementation/operator-guide.md): profiles, commands and report interpretation.
- [Documentation index](docs/INDEX.md): architecture, field references and detailed evidence.

## Try a conversion plan

Requires Python 3.13+ and `uv`. Supply your own source and destination template;
raw saves are not distributed. CLI slots are **1–3**.

```sh
uv sync
uv run ct-convert --help

uv run ct-convert snes-to-ds \
  --snes local-data/source.srm --snes-slot 1 \
  --ds-template local-data/my-ds-save.sav --ds-slot 1 \
  --dry-run
```

Review the plan, then replace `--dry-run` with
`--out local-data/converted.sav --json-report local-data/converted.report.json`.
The destination save can be any save of the other platform; it supplies only
DS-only history and the other slots. The source must be saved on the world map or on
a save point. If a save is refused, the error names the reason and the
`--target-profile chrono_trigger.ds.default` fallback, which keeps the destination's
story and merges player state into it.

Reverse conversion uses a SNES template:

```sh
uv run ct-convert ds-to-snes \
  --ds local-data/converted.sav --ds-slot 1 \
  --snes-template local-data/source.srm --snes-slot 1 \
  --dry-run
```

Forward DS templates may be raw `.sav` or DeSmuME `.dsv`; reverse input must be
raw DS save bytes (the reverse command does not detect `.dsv` wrappers). For an isolated CLI
installation from this checkout, run `uv tool install .` and use `ct-convert`
directly. Automatic template selection requires a separate local fixture catalog;
see the [operator guide](docs/implementation/operator-guide.md).

## Development

Start with the [conversion strategy](docs/overview/conversion-strategy.md),
[field ownership matrix](docs/overview/mapping-matrix.md) and
[implementation contracts](docs/implementation/implementation-plan.md).

```sh
uv run ruff check src tests docs
uv run basedpyright
uv run xenon --max-absolute C --max-modules B --max-average A src tests
uv run pytest -q
```

Tests that need the private saves (the sample corpus and recorded conversions) read them
from `local-data/`, or from the directory in `SAVECONV_LOCAL_DATA`, and skip when they are
absent. From another checkout, point it at the main one, e.g.
`SAVECONV_LOCAL_DATA=/path/to/chrono_trigger_transfer/local-data uv run pytest -q`. The
offline release check is
`uv run python -m saveconv.games.chrono_trigger.release_check --output report.json`; read
`passed` and `complete` in the JSON.

`src/saveconv/core/` holds plans, policies and reports; the game-specific adapters,
planners and writers live in `src/saveconv/games/chrono_trigger/`. Schemas and
curated evidence live in `schemas/` and `data/`; packaged runtime JSON lives in
`src/saveconv/data/`. The [task board](plans/task-board.yaml) tracks completion.

Raw saves, ROMs, emulator states, extracted binaries, tools and reference clones
stay under ignored [local-data/](local-data/README.md). Commit only curated
findings and provenance. Other games and additional shipping platforms are out
of scope.

# Chrono Trigger Save Transport

Move a Chrono Trigger playthrough between SNES and Nintendo DS. The CLI converts
in both directions, but **complete playthrough transport is still unfinished**.
It patches one slot in a destination save template; default profiles retain
that template's story, location, key items and party availability. Keep originals.

## Where the project stands

Confirmed character fields, guarded techniques, names, resources, time and shared
ordinary inventory have implemented transport. Recorded US save families also
have narrow opt-in Cathedral, rescue, cat/candy-history, Silver Points and
household profiles. Gameplay validation covers many character behaviors (growth,
techniques, equipment, the Silver Earring, a knocked-out member) on native
controls, both conversions and actual return trips, plus six-switch chains in
each starting direction.

Opt-in experimental story profiles now carry story progress itself across
platforms, played in game from the 2300 A.D. arrival through the Bike Key,
Robo's join, the Factory, Spekkio's magic, Medina and Heckran's Cave to Zombor.
They accept only recorded story points and reject anything else. Default
profiles still keep the template's story.

A [nine-hop story chain](docs/implementation/story-chain-validation.md) now
continues one SNES-first save family through that route, using normal
game-written saves as the next conversion inputs. Other starting orders and
later campaign progression remain unverified.

[Paired native Tata controls](docs/implementation/native-tata-validation.md)
now isolate the next `5A` → `5D` boundary and pass normal world-save reloads.
The experimental profiles implement a [guarded counter tail](docs/research/story-tata-counter-plan.md)
for an exact sidecar-backed `5A → 5D` return. [Both actual return orders](docs/implementation/story-tata-transport-validation.md)
now pass normal saves, fresh reloads and three reachable receiving consumers.
The original `086` bridge predicate remains pending; this is a bounded Tata result.

Separate experimental [summit](docs/research/story-summit-return-contract.md)
and [Hero Medal](docs/research/story-hero-medal-return-contract.md) return planners
are implemented with exact sidecar, state and item guards. Paired native controls
are recorded, but both actual converted families and their receiving consumers
still need gameplay acceptance. Bent Hilt transport remains pending.

Later campaign progression after the Tata entrance, several character behavior families
and independent release acceptance remain open. Passing file checks or loading a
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
  --ds-template local-data/template.sav --ds-slot 1 \
  --target-profile chrono_trigger.ds.default --dry-run
```

Review the plan, then replace `--dry-run` with
`--out local-data/converted.sav --json-report local-data/converted.report.json`.
The manual forward command defaults to the narrower `chrono_trigger.ds.safe_v1`;
the example explicitly selects the broader profile. Its ordinary inventory
**merges** with the template. Use a `source_inventory` profile for exact shared
ordinary bag counts; key items still remain template-owned.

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

`src/saveconv/core/` holds plans, policies and reports; the game-specific adapters,
planners and writers live in `src/saveconv/games/chrono_trigger/`. Schemas and
curated evidence live in `schemas/` and `data/`; packaged runtime JSON lives in
`src/saveconv/data/`. The [task board](plans/task-board.yaml) tracks completion.

Raw saves, ROMs, emulator states, extracted binaries, tools and reference clones
stay under ignored [local-data/](local-data/README.md). Commit only curated
findings and provenance. Other games and additional shipping platforms are out
of scope.

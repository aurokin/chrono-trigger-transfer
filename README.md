# Chrono Trigger Save Transport

Transport a playthrough between the SNES and Nintendo DS versions of Chrono
Trigger. This Python package has working conversion commands in both directions,
but **faithful playthrough transfer is still incomplete**.

The converter patches one slot in a destination save template. Unmapped state,
including story progression, comes from that template. Keep your original saves.

## Current capabilities

| State | SNES → DS (`chrono_trigger.ds.default`) | DS → SNES (`chrono_trigger.snes.default`) |
|---|---|---|
| Character/Epoch names, money, save count | Transferred | Transferred |
| Silver Points, Cat Food | Readable; template values preserved | Same policy |
| Active party order | Reordered only within the same unique active members | Same guard |
| Level, EXP, HP/MP, growth baselines, stats, shared equipment | Transferred | Transferred when representable |
| Inventory | Ordinary items merged; template key items retained | Shared ordinary items replaced; template key items retained |
| Play time | Transferred, with sub-second loss | Transferred |
| Learned techs, TP, magic access | Transferred together when confirmed and loadouts are representable | Same guard |
| Story/events, map, era, position | Preserved from template | Preserved from template |

Forward inventory merging retains ordinary destination items absent from the source.
Both directions preserve template key items with template story state and report
differing source key quantities as losses. Reverse conversion also reports DS-only
item losses. Tech transfer preserves unrelated flag bits and is skipped as a whole
if any character loadout cannot transfer. Story, location, and party availability
still come from the template; this is not complete playthrough equivalence.
For source-exact **ordinary bag counts**, opt into
`chrono_trigger.ds.source_inventory` or `chrono_trigger.snes.source_inventory`.
These profiles remove absent shared template items and reject malformed,
unsupported, duplicate, or unrepresentable inventory. Key items remain
byte-identical to the target template, with differences reported. The item
crosswalk now follows the game's executable mapping, including barter materials
and the Pendant; see [inventory evidence](data/inventory_transport_evidence.json).

Runtime checks corrected the earlier HP/MP/level, stat, and equipment mappings;
see [character fidelity evidence](docs/implementation/character-fidelity-validation.md).
See the [mapping matrix](docs/overview/mapping-matrix.md) for exact ownership.
The [fair-history audit](docs/implementation/fair-history-validation.md) records
shared resource mappings and trial dependencies. Opt-in
`chrono_trigger.ds.cat_candy_experimental` and
`chrono_trigger.snes.cat_candy_experimental` transport two coupled cat/candy
choices between four exact reviewed post-Marle save families. Both converted
directions and an actual game-written SNES → DS → SNES round trip pass return
travel, all seven trial votes, prison rewards, normal saves, fresh reloads and
no second parcel grant. See the [bounded acceptance record](docs/implementation/cat-candy-transport-validation.md).
This does not admit arbitrary post-Marle saves or general fair/story transport.
Separate `chrono_trigger.ds.silver_points_experimental` and
`chrono_trigger.snes.silver_points_experimental` profiles transfer Silver Points
between reviewed early-fair world-save families. They require a complete,
loss-free player transfer and preserve template trial choices, prizes, Cat Food
and cat population. Native controls reach the 200-point cap on both platforms;
both converted directions pass fresh fair entry, spending and normal save/reload.
Actual game-written returns pass in both platform orders.
See the [currency boundary and acceptance record](docs/implementation/silver-points-transport-validation.md).
Gameplay also exposed and resolved [blank-name dialogue bugs](docs/implementation/name-codec-validation.md)
on both platforms.

Checksums, parser roundtrips, and byte-preservation tests verify file operations.
Template compatibility and the report field `template_band_validation` classify
parsed state; they do **not** establish that a converted save can battle, advance
the story, and save again. Runtime evidence and its limits belong in the
[converted gameplay validation](docs/implementation/converted-gameplay-validation.md).

## Run locally

Requires Python 3.13+ and `uv`. CLI slot numbers are **1–3**.

For an isolated installation from this checkout, run `uv tool install .`, then
use `ct-convert` directly. The package includes its runtime mappings and catalog
metadata; local save templates remain separate inputs.

```sh
uv sync
uv run ct-convert --help

# Inspect a plan using your own destination template.
uv run ct-convert snes-to-ds \
  --snes local-data/source.srm --snes-slot 1 \
  --ds-template local-data/template.sav --ds-slot 1 \
  --target-profile chrono_trigger.ds.default --dry-run

# Write the selected SNES slot into a DS template.
uv run ct-convert snes-to-ds \
  --snes local-data/source.srm --snes-slot 1 \
  --ds-template local-data/template.sav --ds-slot 1 \
  --target-profile chrono_trigger.ds.default \
  --out local-data/converted.sav --json-report local-data/converted.report.json

# Transfer the currently supported reverse fields into a SNES template.
uv run ct-convert ds-to-snes \
  --ds local-data/converted.sav --ds-slot 1 \
  --snes-template local-data/source.srm --snes-slot 1 \
  --out local-data/returned.srm
```

The manual SNES → DS command defaults to the narrower `chrono_trigger.ds.safe_v1`
profile: names, resources, and party. Select `chrono_trigger.ds.default` explicitly
for the broader surface above. DS templates can be raw `.sav` or DeSmuME `.dsv`.

`auto-snes-to-ds` selects from the curated DS catalog and defaults to the broader
profile. It requires local fixture files, which are not distributed with the
repository. Risky or unknown template choices require an explicit override for
writes; an accepted template still does not prove runtime compatibility.
See the [operator guide](docs/implementation/operator-guide.md) and
[template catalog](docs/implementation/template-catalog.md) for this workflow.

## Development

The remaining work is split into acceptance-sized blocks in the
[campaign work plan](plans/campaign-transport.md). The
[reload checker](docs/implementation/runtime-reload-validation.md) reproduces
recorded SNES/DS save-to-runtime comparisons without operating an emulator.

```sh
uv run ruff check src tests docs
uv run basedpyright
uv run xenon --max-absolute C --max-modules B --max-average A src tests
uv run pytest -q
```

The [Cathedral checkpoint validation](docs/implementation/cathedral-checkpoint-validation.md)
records a bounded SNES → DS → SNES round trip using the original pre-event
templates, with gameplay, normal saves, and fresh-process reloads. Opt-in
`chrono_trigger.ds.cathedral_experimental` and
`chrono_trigger.snes.cathedral_experimental` profiles transport recruitment,
organ state, three matched pickup flags, coherent party membership,
and tested same-map position. Separate pickup regression checks cover DS
no-award interactions and the game-written reverse SNES battle/save/reload. They
recognize only recorded US save families, require complete character/name/tech,
gold/save-count, and source-exact ordinary inventory transfer, and reject mismatched key, event,
map, roster, or opaque state. Valid ordinary bag changes are allowed.
Default profiles still preserve story. General story transport and an entire
converter-only playthrough remain unproven.
Separate `chrono_trigger.ds.rescue_experimental` and
`chrono_trigger.snes.rescue_experimental` profiles recognize the recorded
post-rescue, post-farewell stage before Marle rejoins. They retain exact
checkpoint guards and complete player-state coupling. Both directions pass
immediate save/reload, castle/Marle/battle continuation, and Cathedral revisits. See
[rescue validation](docs/implementation/rescue-progression-evidence.md) for
native controls, converted acceptance status, and retained-history limitations.
The [repeated inventory validation](docs/implementation/repeatable-transport-validation.md)
records the subsequent earned, purchased, and consumed-item checks and their limits.
The [earlier gameplay experiment](docs/implementation/converted-gameplay-validation.md)
records additional tech learning and level-up evidence with its separate fixture
limitations.
The [implementation plan](docs/implementation/implementation-plan.md) defines the
work and evidence needed; the [task board](plans/task-board.yaml) tracks it.

- [Documentation index](docs/INDEX.md): contracts, format references, and research.
- `src/saveconv/core/`: plans, policies, byte utilities, and reports.
- `src/saveconv/games/chrono_trigger/`: adapters, planners, writers, and directions.
- `data/` and `schemas/`: machine-readable mappings and contracts.
- `src/saveconv/data/`: runtime JSON resources included in built distributions.
- `local-data/`: ignored saves, ROMs, emulator states, tools, and reference repos.

Preserve opaque bytes and apply only explicit plan writes. Commit curated
findings, hashes, and provenance; never commit raw saves, ROMs, emulator states,
extracted binaries, tool binaries, or cloned reference repositories. Multi-game
support remains outside the active work.

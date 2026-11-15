# Chrono Trigger Save Transport

Continue a Chrono Trigger playthrough between SNES and Nintendo DS, in either
direction, or between DS and the pinned Steam PC build through the bounded CLI.
The default campaign profiles transfer the source's story, location,
party, characters, techniques, equipment and shared inventory into **one slot** of
an existing destination save. Other slots and unowned bytes stay unchanged.
Keep your originals; the inputs are never modified.

Prefer not to install anything? The same converter runs as a static browser page
(`web/`, see [the web page guide](docs/implementation/web-page.md)); files stay on
your computer.

## Install

Requires **Python 3.13 or newer**. No ROM or emulator is needed to convert a save.
The Steam commands also require your own pinned `Chrono Trigger.exe` (build 11890051).
Supply your own battery saves; saves, ROMs and emulator states are not distributed.
Version **1.1.0** (October 28, 2026). Download the wheel attached to the `v1.1.0`
GitHub release (or build it from a checkout with `uv build`) and install it:

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install /path/to/saveconv-1.1.0-py3-none-any.whl
ct-convert --version
```

On Windows, create the environment with `py -3.13 -m venv .venv` and activate it
with `.venv\Scripts\Activate.ps1` in PowerShell. To build from a checkout instead,
install `uv`, run `uv build`, then install the wheel from `dist/`. For an isolated
CLI install with `uv`, use `uv tool install /path/to/saveconv-1.1.0-py3-none-any.whl`.

## Convert a save

Save on the **world map or a save point** first, then close the emulator. Choose
populated, checksum-valid source and destination slots; slot numbers are **1–3**.
Create a normal in-game save in an unused destination slot before using it as a
template. Its chapter does not need to match: the campaign profiles replace its
story and location with the source's. Its platform-only history remains available.

Preview a conversion with your own paths; direction is detected automatically:

```sh
ct-convert convert source.srm my-ds-save.sav --dry-run
ct-convert convert source.dsv my-snes-save.srm --dry-run
```

When exactly one valid slot is populated, it is selected and announced. Otherwise
add `--source-slot N` and `--destination-slot N` (1–3). Remove `--dry-run` to
write `<destination-stem>-continued.<ext>` beside the save to continue on, or choose
`--out PATH`. The existing `snes-to-ds` and `ds-to-snes` commands and their flags
also work. Use `--keep-destination-story` to move player state while keeping the
destination's story.

The summary shows what moved, what was kept and any losses. Use `--json-report PATH`
for a machine-readable report, or `--dry-run --print-plan` for detailed plan JSON.
Existing output saves, restoration files and reports are refused unless you add
`--force`; inputs are always protected from output aliases.

Keep any `<output>.saveconv.sidecar.json` **restoration file** beside the output:
it holds values the other platform cannot represent, for restoration on a return
trip. The converter announces whether one was used. It checks the source's normal
filename first, then uses a restoration file from the same folder only if exactly
one matches the platform, slot and play history. For files kept elsewhere, or
multiple matching files, use `--sidecar-in PATH`. A JSON report is separate.

Load the selected output slot in the destination game. Check the chapter and
location, party, equipment, inventory and relevant story interactions; make a
normal in-game save and reload it before continuing. File checks alone do not
establish that every route plays correctly. See the
[operator guide](docs/implementation/operator-guide.md) for return trips,
refusals, report details and recovery after an interrupted write.

## Supported scope and limits

- Validated games: **Chrono Trigger (USA/Japan)** for SNES/Super Famicom and **Chrono Trigger (USA/Europe)
  (En,Fr)** and **Chrono Trigger (Japan) (En,Ja)** for DS. Other regions, re-releases, revisions and ROM hacks are unverified; exact game hashes and tested emulator versions are in
  [declared versions](data/declared_versions.json).
  Choose `--snes-version usa` or `--snes-version japan` for the SNES source or
  destination. When exactly one name encoding reads fully, omission selects it and announces
  the choice. Otherwise USA remains the fallback; names cannot prove cartridge region. A `Version check:` warning can also indicate name bytes outside
  the selected text format. It appears on stderr, in the JSON
  report and in the browser summary. It does not identify a cartridge region. On a
  source save it never blocks conversion; on a DS → SNES destination it does,
  because writing names with the wrong version garbles them in the game, and the
  refusal names the other `--snes-version` when the names read correctly there.
  An unsupported custom name can also trigger it. A run without
  warnings does **not** establish that a save comes from a supported version:
  other versions can write identical-looking saves.
- Japanese SFC kana names map to Japanese DS with `--snes-version japan` and
  `--ds-version japan` on SNES → DS. A USA/EU DS destination keeps its own names
  with a reported loss and exact sidecar return. Shared blank/digit names transfer
  directly. See [Japanese SFC evidence](docs/implementation/japanese-sfc-validation.md).
  On the browser page, choose the version under each file (USA or Japan for SNES;
  USA, Europe or Japan for the DS save you continue on).
- English, French and Japanese DS names are supported, including native French accents
  and six-letter USA/EU names. Japanese DS entry has five positions. A name SNES
  cannot hold keeps the destination name, reports the loss, and travels in the restoration file for an exact return. See the
  [EU evidence](docs/implementation/european-ds-validation.md) and
  [Japanese DS evidence](docs/implementation/japanese-ds-validation.md).
- Raw SNES `.srm` and DS `.sav` battery saves are supported. DeSmuME `.dsv`
  works as a DS source or destination; malformed wrappers refuse.
  Emulator states are not supported.
- SNES/DS campaign continuation covers world-map and save-point saves through `D6` (the
  final battle), including New Game+ playthrough state. The target file's title
  screen New Game+ unlock stays the template's unless you opt into
  `--unlock-new-game-plus` with source completion proof ([guide](docs/implementation/operator-guide.md#optional-title-new-game-unlock)).
- DS-only items cannot be used on SNES. Losses and clamps are reported; a sidecar
  restores only supported values under its binding and played-value rules.
- To keep the destination's story and move player state instead, use
  `--keep-destination-story` (the corresponding `*.default` profile).
  Automatic template selection needs a separate local save catalog.
- **Steam (PC), build 11890051:** bounded **CLI** commands
  `ds-to-steam` and `steam-to-ds` are included in 1.1.0.
  Supply your own `Chrono Trigger.exe`
  with SHA-256 `8fe9d75e4cdc279645c5bc932fc163fd67147255fc0c673ac45bbf0a6d2e00d7`;
  any other executable is refused. Cipher material is derived in memory and never
  shipped. The browser page continues to support SNES/DS only.
  Steam admission covers first-cycle story counters `03–21` and sampled
  `27/2D/2E/33/34/37/3C/4C/4D/4E/5D/6C`, world-map counters `5D–C2`, `C4–CE`, `D0–D6`,
  the Ocean Palace point `C3`, the idle Blackbird cell point `CF` with live confiscation, a bounded
  New Game+ start from a completed save, and saved Arena training (its consumables
  travel as reported losses and return through the sidecar), subject to story,
  cycle, local-state and vehicle gates on **both** saves, plus source save-kind,
  item, stat, roster and name checks. This
  is a planner boundary, not native qualification of every counter or route. Names
  must fit the existing individual UTF-8 byte lengths and the admitted ASCII
  mapping. Other mid/late states, unsupported vehicle transitions, active Arena
  locations and unknown local/script state are refused; see the
  [gate matrix](docs/implementation/steam-gates-validation.md) and
  [world-save evidence](docs/implementation/steam-world-validation.md) and
  [late-scope evidence](docs/implementation/steam-late2-validation.md).
  [Steam evidence](docs/implementation/steam-cli-validation.md) and the
  [independent review](docs/implementation/steam-review-validation.md) record limits.

[M1–M39 and M41](plans/project-completion.md) are closed; M40 remains open. Validation includes
native paired saves, automated load/save/reload and targeted play, including the
ending and DS-only return trips. The [1.1.0 release notes](docs/release-notes-1.1.0.md)
state the evidence and remaining gaps; the [project status](docs/overview/project-status.md)
and [documentation index](docs/INDEX.md) link the detailed records.

<a id="steam-cli"></a>
## Steam CLI

Install the 1.1.0 release wheel, build one from this checkout (`uv build`), or
run `uv run ct-convert` directly. Work from **backups outside the live Steam save
folder**, with the game closed. Choose an already populated manual slot; use
slots 1 or 2 for the natively established import procedure.

```sh
ct-convert ds-to-steam \
  --ds source.sav --ds-slot 1 \
  --steam-template steam-folder-backup --steam-slot 2 \
  --steam-exe "/path/to/Chrono Trigger.exe" \
  --dry-run --json-report forward.report.json

ct-convert steam-to-ds \
  --steam steam-folder-backup --steam-slot 2 \
  --ds-template my-ds-save.sav --ds-slot 1 \
  --steam-exe "/path/to/Chrono Trigger.exe" \
  --dry-run --json-report return.report.json
```

Replace `--dry-run` with `--out new-steam-folder` for the first command, or
`--out continued.sav` for the second, and use a fresh report path too. A Steam
argument can instead name the selected `save_NN.bin`; forward output is then a
single encrypted slot file. Manual slot 4 maps to `save_20.bin`; `save_03.bin`
is Resume and cannot be selected. `meta.bin`/`common.bin` and every other file in a
folder template are copied unchanged; default/Continue selection stays unchanged.
The command writes a return sidecar beside the output file or folder, outside
that folder. Retain it and pass `--sidecar-in PATH` after copying or playing the
save under another path. Refusals return exit 2 and report the gate reason.

Follow the [Steam operator procedure](docs/implementation/operator-guide.md#steam-cli)
for Windows/Linux/Steam Deck installation, Cloud handling, explicit slot loading,
backups and recovery. The CLI creates outputs; it does not install them or control
Steam Cloud. Online reconciliation and native Windows/Deck acceptance remain
unverified. SNES ↔ Steam uses **two steps through a real DS template** with the
existing SNES ↔ DS commands; there is no direct command or fabricated DS template.
Keep each hop's sidecar. The Steam hop ignores an automatically discovered
SNES/DS sidecar and reports why, so the intermediate DS save can stay at its
original path. An explicit `--sidecar-in` must belong to the DS/Steam pair;
passing a SNES/DS sidecar refuses. Returning shared state does not establish
restoration of all losses across three platforms.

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

These run locally before every commit; the GitHub workflow is manual-only.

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
`src/saveconv/data/`. The [milestones](plans/project-completion.md) track completion.

Raw saves, ROMs, emulator states, extracted binaries, tools and reference clones
stay under ignored `local-data/`. Commit only curated
findings and provenance. Other games and additional shipping platforms are out
of scope.

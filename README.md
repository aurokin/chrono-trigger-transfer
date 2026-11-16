# Chrono Trigger Save Transport

Continue your Chrono Trigger playthrough between SNES and Nintendo DS in either direction.
The converter copies your story, location, party and player state into one selected slot
of an existing save for the other version, leaving your original files untouched.
It also supports bounded DS ↔ Steam transfers with your own game executable.

## Install

Requires Python 3.13+ and, for this checkout, [uv](https://docs.astral.sh/uv/).
From the checkout:

```sh
uv sync
uv run ct-convert --version
```

The examples below use `ct-convert`; prefix it with `uv run` from the checkout.
A release wheel can instead be installed in a Python 3.13+ virtual environment
with pip. **1.1.0 is the published release; these instructions describe the next
1.2.0 command**, currently on master. No ROM or emulator is needed for SNES/DS
conversion. Supply your own normal battery saves, not emulator states.

## Continue on the other version

Save on the world map or at a save point, close the game/emulator, and back up
both files. The **first file** contains your playthrough; the **second file** is
an existing save to continue on. Create a normal in-game save in its chosen slot
first; its chapter need not match.

These examples were run on real corpus saves copied to the illustrated filenames:

```sh
ct-convert snes.srm ds.sav
ct-convert ds.sav snes.srm
```

The first prints, among its summary lines:

```text
Continuing your SNES save on DS.
Source slot 1 was chosen automatically.
Destination slot 1 was chosen automatically.
Wrote ds-continued.sav (raw DS save).
Load slot 1; check your party and inventory, then save and reload in game.
```

The second prints `Continuing your DS save on SNES.` and
`Wrote snes-continued.srm (SNES save).` The full summary names moved state,
what the destination kept, losses, version assumptions and restoration files.
With multiple usable slots, choose `--source-slot N` and `--destination-slot N`
(1–3 for SNES/DS). Choose `--out PATH` for another output name.
Use `--preview` to see the summary without writing save or restoration files;
`--report PATH` writes JSON for previews and real conversions. Existing outputs require `--force`.

Keep **`<output>.restoration.json`** beside the save. After playing and saving
on DS, return using the latest DS save and your SNES save:

```sh
ct-convert ds-continued.sav snes.srm --out returned.srm
```

The converter announces the restoration file it used. If you rename or move a
save, keep its restoration file too; use `--restoration-file PATH` if automatic
discovery cannot identify it. A restoration file only brings back supported
captured values; played changes take precedence. See the [player guide](docs/implementation/operator-guide.md).

## What travels

The default carries the whole shared playthrough through the final battle:
story, location, keys, available party, characters, techniques, ordinary inventory,
gold, play time, names, and battle/message settings. Ordinary items replace the
destination's counts, including items consumed to zero. Button layout,
platform-only settings, unowned bytes and other save slots stay the destination's.
To move player state while keeping the destination's story, location, keys and
party availability, add `--keep-destination-story`.

DS-only gear/items cannot be used on SNES; gear is removed and stats recomputed.
The restoration file carries supported DS-only items, history, Arena training,
DS-area progress and names or capped values the other game cannot hold.
Equipment changed during play stays changed; displaced captured gear can return
to the bag when there is room. Sub-second SNES time is lost. Review every loss.
DS-only content opens according to the carried SNES progress; saves made **inside**
DS-only areas are refused. Leave the area and save elsewhere before converting.

Supported versions are USA SNES, Japanese Super Famicom, and USA/Europe/Japan DS
(the revisions in [declared versions](data/declared_versions.json)). Choose
`--snes-version usa` or `japan` to match your game. Omission selects the only
readable name encoding, or announces a USA assumption when both work; saves do
not prove region. Incoming kana may require `--ds-version japan` or `usa`
(`europe` uses USA rules). Unrepresentable names keep the destination spelling
and return through the restoration file. Raw DS `.sav` and DeSmuME `.dsv` work
in both directions. New Game+ playthrough state travels normally; add
`--unlock-new-game-plus` to carry a proven completed game's title-screen unlock.

## Steam

Use backups outside the live Steam save folder, with the game closed. Supply your
own build **11890051** `Chrono Trigger.exe`; other executable hashes are refused.
For example, with a populated manual slot 2 saved as `save_01.bin` and an existing
`to-steam` output directory:

```sh
ct-convert steam-ds.sav save_01.bin --source-slot 1 --destination-slot 2 --steam-exe "Chrono Trigger.exe" --out to-steam/save_01.bin
ct-convert to-steam/save_01.bin steam-ds.sav --source-slot 2 --destination-slot 1 --steam-exe "Chrono Trigger.exe" --out from-steam.sav
```

A Steam argument may also be a backed-up save folder. Admission is bounded by
story, local state, vehicles, names and other guards on both saves; see the
[gate matrix](docs/implementation/steam-gates-validation.md) and
[late scope](docs/implementation/steam-late2-validation.md).
SNES ↔ Steam requires **two steps through a real DS save**, retaining each hop's
restoration file. Three-platform loss restoration is not guaranteed. Follow the
[Steam import and Cloud procedure](docs/implementation/operator-guide.md#steam-cli)
before installing anything; conversion does not manage Steam or Cloud.

## Evidence and limits

Validation includes native paired saves, automated load/save/reload, targeted play
through story consumers, endings and DS-only returns, and the owner's real SNES
and DS saves. The [M47 check](docs/implementation/m47-shape-validation.md)
reproduces **944 frozen cases** and the full corpus return sweep. These checks
do not prove every route plays correctly. Long continuous playthroughs remain
in progress (M43); online Steam Cloud reconciliation and native Windows/Deck
imports remain open (M40). Windows evidence is CI only. Real hardware and
emulators other than the declared test cores have not been verified.

The [browser page](https://chrono-trigger-save-transport.vercel.app) converts
SNES/DS locally without uploading saves. It still runs released 1.1.0; the new
page for this command/API is pending M49. See the [web guide](docs/implementation/web-page.md),
[project status](docs/overview/project-status.md) and [documentation index](docs/INDEX.md).

## Development

```sh
scripts/check.sh
uv run python -m saveconv.research_cli --help
```

T0 runs lint, types, complexity and tests with and without private saves.
Set `SAVECONV_LOCAL_DATA` to your private corpus root in another checkout.
The [release checklist](docs/implementation/release-checklist.md) covers the
944-case qualification and packaging. Start architecture work with the
[mapping matrix](docs/overview/mapping-matrix.md) and [process](plans/process.md).
Raw saves, ROMs, executable bytes, emulator states and tools stay in ignored
`local-data/`; only curated findings and provenance are committed.

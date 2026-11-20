# 1.2.0

Released November 19, 2026 (tag `v1.2.0`). The wheel, source archive and `SHA256SUMS`
are attached to the GitHub release; no package index upload.
[Changelog](../CHANGELOG.md) · [Player guide](implementation/operator-guide.md) ·
[Project status](overview/project-status.md)

## Scope

1.2.0 continues a Chrono Trigger playthrough between SNES (USA, or Japanese Super
Famicom) and Nintendo DS (USA, Europe, Japan) in either direction, and keeps the bounded
command-line DS ↔ Steam conversion from [1.1.0](release-notes-1.1.0.md). Python 3.13+ is
required; the wheel has no runtime dependencies. No ROM, executable, save or key
material ships.

This release changes how the tool is used. There is one command:

```sh
ct-convert SOURCE DESTINATION
```

It works out the direction, picks the slots when there is only one choice, names the
output, writes a new file and never changes the two inputs. An existing output is
refused unless `--force` is given. `--preview` writes nothing. The 1.1.0 subcommands
and the old option names are gone. A SNES ↔ DS restoration file is now
`<output>.restoration.json`. The file format is unchanged, and a file with the old
`.saveconv.sidecar.json` name beside the source is still found (by code inspection; no
1.1.0-written file was replayed for this release).

The [browser page](https://chrono-trigger-save-transport.vercel.app) was redesigned from
scratch on the same engine and produces the same bytes as the command. It covers
SNES ↔ DS; Steam remains command-line only.

## What changed for a player

- The summary says what moved, what the destination kept, and each loss by name, and
  whether a restoration file was written or used. A refusal leads with its cause and
  the next step.
- DS-only gear, items, records, Arena state and bonus-area progress stay behind when
  going to SNES and come back with the restoration file. Gear taken off during SNES
  play returns to the bag.
- A save made inside the Arena of the Ages, Lost Sanctum or Dimensional Vortex is
  refused: leave the area and save on the world map or at another save point.
- Battle speed, message speed and the other shared options travel with the game.
- When no SNES version is chosen and the names fit only one version, that version is
  used and the result says so. Names that fit both are read as USA, with a note.
- `--keep-destination-story` keeps the destination's story, location and party
  availability, and replaces ordinary inventory exactly.

## Evidence

- Release qualification: 944 frozen cases, all passing with none unavailable. These
  are byte comparisons, not gameplay.
- The owner's own SNES and DS saves were converted and played on the other platform
  (Black Omen through Crono's revival and the Cyrus quest on DS; Cathedral through the
  trial on SNES). DS-only gear returns were checked in game on three destinations.
  Lost Sanctum quests and the Dimensional Vortex were played from SNES-origin saves.
- A full-corpus round trip converted 197 of 200 slots and restored all of them; the
  three refused slots have damaged item bags.
- The page's downloads matched the command byte for byte in Chromium, Firefox and
  WebKit ([record](implementation/m49-page-validation.md)).

## Known gaps

- Two continuous converted playthroughs from `6C` toward the ending (one per platform)
  are still in progress. At release they had passed `BD` on SNES and `D4` on DS with no
  converter defect found; the ending and New Game+ on those runs are unverified.
- DS-only bag order can change on a return trip. One Arena flag (`2137&02`) is not
  carried. The reward of an unfinished Lost Sanctum quest inherited from a destination
  save is unproved.
- Real hardware, emulators other than the declared test cores, and other game
  revisions are unverified. Windows evidence is CI only.
- The page is untested on physical phones, in Safari itself and with screen readers.
- Steam: online Cloud reconciliation and native Windows/Steam Deck imports remain
  unverified; the pinned build is 11890051.
- The version guard reads names only; a renamed party can hide a save's region.

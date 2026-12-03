# Player guide

This guide describes release 1.3.0. [Install from a checkout](../../README.md#install); with uv, prefix the examples' `ct-convert` with `uv run`.
All conversion examples below were run with real private saves copied to these
filenames; use your own files. Keep the original saves and all restoration files.

## Before converting

1. Make a normal in-game save on the world map or at a save point, then close
   the game or emulator. Emulator save states are not battery saves.
2. Back up the whole source and destination files. The source contains your
   playthrough; the destination is the save to continue on.
3. Choose a populated, checksum-valid slot in each file. Create a normal save
   in the destination game first if necessary. Its chapter need not match.
4. Review a preview, then write a new output. Load its selected slot, check the
   chapter, location, party, equipment, inventory and options; save and reload
   normally before continuing. A successful conversion alone is not gameplay proof.

Only one destination slot is replaced. Other slots, unowned bytes and platform settings are preserved. The optional title unlock also writes the file-level
New Game+ gate and its required checksum.

## SNES to DS

Use a raw SNES `.srm` and a raw DS `.sav` or DeSmuME `.dsv`:

```sh
ct-convert snes.srm ds.sav --preview
ct-convert snes.srm ds.sav
```

The real write announces `Wrote ds-continued.sav (raw DS save).` and the slot to
load. When exactly one slot is usable it is chosen and announced. Otherwise add
`--source-slot N` and `--destination-slot N`; SNES/DS slots are numbered 1–3. The default output is `<destination-stem>-continued.<ext>`. Use `--out PATH`
for another name. Existing outputs, reports and restoration files require `--force` to replace; even with it, inputs are protected.

The default carries the source's whole shared playthrough: story, location, available party, keys, character state, techniques, gold, names, play time,
shared ordinary items and settings. Ordinary quantities replace the destination's;
items used or sold to zero stay gone. Destination-only content follows the rules below. A source saved one tile off a save point can load off that tile;
the DS Tyranno Lair save point remains hidden until its native floor switch.

## DS to SNES

```sh
ct-convert ds.sav snes.srm
```

This announces `Wrote snes-continued.srm (SNES save).` A valid DeSmuME `.dsv`
can be used directly as the source. DS-only items are omitted from the SNES bag; DS-only gear is unequipped and stats recomputed for the remaining gear.
The summary names losses and the restoration file that can bring them back.

## Return trip and renamed saves

Save normally after playing on the other version, close the game and use the **latest** save as the source. For the output of the first example:

```sh
ct-convert ds-continued.sav snes.srm --out returned.srm
```

In this real example the summary included:

```text
Restoration file used: ds-continued.sav.restoration.json; 1 value restored.
```

Keep `<output>.restoration.json` beside each output, including after copying it into an emulator's save folder. A file named for the source is tried first.
Otherwise the folder is scanned: exactly matching recorded progress markers can
identify one restoration file by content. Other candidates are named, not silently
applied. After play or a rename you may need `--restoration-file PATH` explicitly.
Rename its companion to match the new save name, or keep its old name and select it. Older restoration files with the historical suffix are still readable.

Binding checks the game, opposite direction, selected slot and non-decreasing play time, save count and character EXP. A matching name alone is not proof.
New Game+ continues the same playthrough: a save that started New Game+ after a
first-cycle conversion still binds, though its play time (and, on SNES, its save count)
restarted; EXP must still not decrease. What the new cycle resets comes from the save,
not the file: play time, gold, the Blackbird stash, DS-only quest items, DS-only chests
and the cycle's DS map, area, Arena and Lost Sanctum/Vortex progress are left out, and
the summary counts them. DS-only gear returns to the bag, as New Game+ unequips it. A
file written during a New Game+ cycle follows the save into a later cycle too: a play
time below the recorded one is read as a new cycle when no character's EXP is lower
([evidence](m43-ngplus-return-validation.md)).
For ordinary captured fields, restoration requires that the returning save still
holds the exported value and the plan owns the field. Played values win; the report explains skipped restorations. Folder discovery requires exact progress
markers; an explicit file can bind after progress under the non-decreasing rule. Keep the right file with its save: these checks cannot prove ancestry.

Restorable values include unrepresentable names, narrowed full-width DS names,
over-limit gold, SNES save counts above the DS cap of 99, supported DS-only items
and gear, DS records, Arena training, DS-area progress and adventure clear counts.
SNES bag order returns for surviving items; new items follow afterward, with
played quantities. DS bag order may change. Sub-second SNES time does not return.
`--no-restoration-file` disables both reading and writing. `--strict` refuses losses a restoration file cannot cover; review the losses before relaxing it.

On a bound DS return, captured DS-only bag items replace the destination's set, so an older template cannot add copies. Gear changed during SNES play stays
changed; displaced captured gear goes into the DS bag if there is space. Capacity losses are reported. Captured DS history merges by its stated rules
(registries by OR; Arena and DS-area data within their cycle rules).
Without a bound file the destination's exclusive set/history stays instead.
An SNES save in New Game+ proves a finished game, with or without a file: the DS
Extras gain what every ending unlocks, the story movies and the music list, and the
clear count becomes at least 1. Which ending was seen is not in an SNES save, so the
Ending Log, the ending movies and Magus's Extras entry stay the destination's; the
summary says so.
A restoration file is private save data, separate from a JSON report.

## Keep the destination's story

```sh
ct-convert snes.srm ds.sav --out keep-story.sav --keep-destination-story
```

This moves player state while keeping the destination's story, location,
available party and key items. Active-party changes only reorder the same
members. Ordinary shared items still replace counts exactly in **both** directions.
Techniques, TP and magic access move as one unit only when compatible with the
retained story and loadouts; otherwise the destination's unit stays and is reported.
Silver Points and Cat Food stay with the destination's story in this mode.
Use the default for continuing the source playthrough.

## Settings, DS-only content and warnings

Battle/message speed, Active/Wait, cursor memory and window background travel.
Button assignments, battle-gauge layout and platform-only settings remain the
destination's, including on a return with a restoration file. Check Options on load.

DS content opens from the carried SNES progress, including the qualified Black
Omen/movie gates. The destination keeps its DS-only history on a first trip;
that is inherited history, not proof that the source played those areas.
Campaign saves made inside the Arena of the Ages, Lost Sanctum or Dimensional
Vortex are refused: leave and save on the world map or at another save point.
A normal world save after leaving a Vortex is supported, including its retained DS input latch.

The DS play clock stops at 99:59:00; SNES stops at 99:59:59. Moving the
last 59 seconds to DS reports a loss and keeps them in the restoration file for
the return trip. A clock stopped at the native cap still permits restoration,
including with restoration files written before this correction.
A stale return-location tuple from an area does not by itself block an outside save.

`Loss:` names something the destination cannot store; read whether it is
restorable in the report. Limited counts and unsupported equipment are not
silent. Unusual technique data within the game's eight-tech bounds travels as
saved with a named warning; data that could read beyond the tech list refuses.
Stored derived stats that the source menu would not reproduce travel as stored.
The platforms' native stat caps still apply. See the
[ownership reference](../overview/mapping-matrix.md) and [reverse rules](reverse-representability.md).

## Versions and names

Supported: USA SNES, Japanese Super Famicom, USA/Europe DS (English/French) and
Japan DS (Japanese/English), at the [declared revisions](../../data/declared_versions.json).
Other revisions and hacks are unverified. `--snes-version usa` or `japan` selects
the source decoder or destination encoder. If exactly one encoding reads all
names it is chosen when omitted; otherwise USA is assumed and announced once.
Names do not establish region: many bytes mean different readable glyphs in both.
Choose your actual game even when no warning appears.

Japanese SFC kana can transfer to Japanese DS. Use `--ds-version japan`; a Japanese
slot language can select it automatically. Incoming kana onto an ambiguous DS
save asks you to choose `japan` or `usa` (`europe` is synonymous with `usa`).
USA/EU DS keeps its own spelling when it cannot hold kana, reports the loss and
captures the original for return. English/French DS names that do not fit SNES
similarly keep each destination name. There is no silent truncation or transliteration.
Played renames take precedence over restoration. Supported French accents and
six-letter USA/EU names are covered; native Japanese DS entry has five positions.

## DeSmuME .dsv

A valid `.dsv` works as source or destination without extraction. DS output
normally keeps the destination wrapper. `--out-format raw` or `dsv` overrides
that choice; a filename extension alone is not an override. A malformed recognizable
wrapper refuses: export a complete battery save from DeSmuME and retry.
Keep the restoration file named for the actual `.dsv` after renaming or copying.
Other emulators' formats have not been qualified.

## Optional title New Game+ unlock

New Game+ playthrough state travels in the default mode. The destination's
**title-screen** unlock remains its own unless `--unlock-new-game-plus` is added.
The source must prove completion through a valid file-level gate, the selected
slot's New Game+ latch, or the DS cycle completion bits. An ordinary late story
position alone is insufficient. With no proof, the option warns and skips the
unlock; an already unlocked destination stays unlocked. Unsupported DS settings
records refuse the option. It is unavailable on the Steam hop. The report's
`newGamePlus` explains completion proof, title state and whether it was carried.

## Refusals and what to do

Refusals normally exit 2 and print one `error:` line. Read its instruction first.
A requested report is written for recognized pre-write refusals when possible;
parser/path/transaction failures need not leave a report. A preview writes no save or restoration file. With `--report PATH`, it writes
the requested report with status `preview` or `refused`.

| Refusal | Action |
|---|---|
| Empty/unusable slot, several usable slots | Save in-game, choose `--source-slot` / `--destination-slot`; do not repair another slot to convert this one. |
| Wrong/unrecognized save record | Supply the whole battery save, not an emulator state or extracted slot. |
| Damaged bag | Use an undamaged in-game save; missing item numbers or counts outside 1–99 are not native. |
| DS-only area | Leave the area and save elsewhere on the world map or at a save point. |
| Not at a save point / unsupported story position | Make a supported normal world/save-point save through the final battle. |
| Unreadable names / version choice | Match `--snes-version` to your game; choose `--ds-version` for kana when asked; retry with a supported save. |
| Inconsistent techniques or character data | Save again in the source game; use an undamaged save if it persists. |
| Wrong/unreadable restoration file | Choose the file from this save's earlier opposite-direction conversion and slot. Do not substitute a report. |
| Both files on the same platform | Choose a source and destination from different platforms. |
| Existing output | Choose a fresh output path, or deliberately replace artifacts with `--force`. |
| Output conflict / input alias | Choose distinct paths outside protected input trees; `--force` cannot overwrite inputs. Case-only and normalized Unicode aliases are also protected. |
| Unrestorable loss under strict mode | Keep restoration enabled; otherwise review losses before omitting `--strict`. |
| Wrapper error | Export a complete raw battery save from the emulator. |
| Steam gate | Follow the specific gate reason; unsupported locals, vehicles, names, cycles and locations cannot be bypassed. Use the required executable and real DS intermediate. |
| Other conversion failure | Preserve the inputs and detailed report; use a supported save and report the exact error. |

## Steam CLI

DS ↔ Steam uses the same command with `--steam-exe` on every run, previews included.
Only build **11890051**, executable SHA-256
`8fe9d75e4cdc279645c5bc932fc163fd67147255fc0c673ac45bbf0a6d2e00d7`, is supported.
Cipher tables are derived in memory from your own executable; none ship.

The [README examples](../../README.md#steam) were run both ways with the pinned
executable. DS slots are 1–3; Steam manual slots are 1–20. Prefer populated slots
1/2 for the natively established import procedure: they map to `save_00.bin` and
`save_01.bin`. Manual slot 4 is `save_20.bin`; `save_03.bin` is Resume and cannot
be selected. A Steam argument can be a folder or the selected slot file; single-file
outputs should keep their manual filename before they are reused as a source.
Folder outputs preserve all companions, including meta/common, byte-for-byte;
default/Continue selection remains unchanged. Reports and restoration files stay
outside the Steam folder. `--keep-destination-story`, title unlock and DS wrapper
overrides are unavailable on the Steam hop.

Both saves must pass the [gate matrix](steam-gates-validation.md),
[world](steam-world-validation.md) and [late](steam-late2-validation.md) boundaries.
Admission covers opening and sampled later saves, qualified world saves through
D6, Ocean Palace C3, idle Blackbird CF, bounded completed-source New Game+ and
saved Arena training; this does not qualify every route. Active Arena locations,
unknown script/local state and unsupported vehicles refuse. Names must fit the
existing individual UTF-8 byte lengths and admitted ASCII mapping.

For SNES ↔ Steam use two steps through a **real DS save**. Retain both hops'
restoration files. The Steam hop ignores an automatically discovered SNES/DS
restoration file with a note; explicitly supplying the wrong pair refuses.
DS/Steam exact and played returns use their validated snapshot rules, not a
three-platform guarantee. See [Steam restoration evidence](steam-e2e-fix-validation.md).

### Locate, import and recover

The steps below were followed on Windows and on Linux (Proton) with one save on
December 3, 2026 ([record](m40-windows-cloud-validation.md)). Steam Deck is unverified.
The [Cloud/import research](../research/steam-cloud-import.md) has the background.

1. Close the game on every device. Back up and hash the **whole actual save folder**
   outside it. Windows uses the actual Documents known folder (possibly redirected),
   then `My Games\Chrono Trigger`. Linux/Deck uses the active library's
   `steamapps/compatdata/613830/pfx/drive_c/users/steamuser/Documents/My Games/Chrono Trigger/`,
   not the host's Documents. Userdata `613830/remote` is not the installation target.
2. For the normal online-client procedure, disable per-game Cloud under Properties →
   General and verify OFF before replacing files. Exiting Steam as well is an extra
   precaution; the recorded Windows run left it running. Offline Mode alone delays
   sync. Preserve app-613830 userdata/cache separately if present.
3. Choose an already populated manual slot 1/2, fresh-loaded with Cloud OFF. Convert
   against an external backup, preview first and review the real output's hash.
4. Replace only the chosen manual slot in the actual folder and verify its hash.
   Keep meta/common, Resume, account marker and other slots. Established existing-slot
   imports need no timestamp edit. Keep stray `.bin` backups outside Cloud's folder.
5. Start Steam with Cloud OFF, explicitly Load the chosen manual slot, inspect and
   play a relevant interaction, save to that slot, exit and fresh-load. Freeze the
   accepted whole folder separately; native saves may update companions.
6. Leave Cloud OFF until you want the save on your other devices, and back up first.
   In the recorded run, switching it back on showed "Out of sync" and uploaded nothing
   until the game was started and closed; the imported save then went up unchanged and
   reached the second machine byte for byte. If the server changed meanwhile (another
   device played, or a device that had never synced came online), Steam shows a
   **Cloud Conflict** dialog that gives only two dates: Local Save keeps this folder,
   Cloud Save replaces it. Cancel if you cannot tell which is which; do not delete
   caches or change timestamps to force an upload.

For a client **already in Offline Mode**, the recorded herb procedure keeps Steam
running and Cloud ON: close only the game, back up/hash the whole actual folder
and userdata/cache, convert externally, replace only the populated manual slot,
explicitly Load, play, save and fresh-load by restarting only the game. Keep the
client offline. For recovery, close the game, retain failed files/logs and restore
the complete backup and separately captured userdata/cache while still offline.
Only the normal online procedure above was followed with Cloud switched back on.

For normal online-client recovery, close the game, disable Cloud and exit Steam;
retain failed files externally and restore the **complete** chosen backup with
companions, then fresh-load with Cloud OFF. Do not merge conflicting meta/common
or restore stale cache as a sync command. To put a known set back on the server as
well, switch Cloud on again afterwards and start and close the game (seen once). A
slot file that is only missing from the folder is downloaded again at the next launch.

## Interrupted writes

Keep originals: a power loss can leave output, report and restoration file from
different attempts. Copy all artifacts and hidden backups to a recovery directory
before retrying. Handled rollback failures name retained backups of the form
`.<destination name>.<random suffix>.bak`; identify them by known hashes, not age.
Prefer rerunning preserved inputs into fresh paths after previewing the same slots
and mode. Restore a known previous save only with its matching restoration file
and report. Review bindings, load the chosen slot, save and reload in-game.
Handled failures and process-kill boundaries have tests; power-loss durability,
inside-rename interruption and concurrent writers remain unverified. See
[recovery qualification](../../data/process_kill_recovery_qualification.json).

## Read the JSON report

```sh
ct-convert snes.srm ds.sav --out reported.sav --report conversion.json
```

`status` is `converted`, `preview` or `refused` in the shared result structure;
CLI preview prints text and writes a report when requested. `source` / `destination` identify platform, version
and **one-based** slot; `output` gives filename, format and `loadSlot`.
Read `moved`, `kept`, `losses`, `warnings` and `notes` first. Entries have stable
`kind` identifiers and player text; item lists carry `name`, `id`, `count`.
Each loss says whether it is `restorable`. `restorationFile` records what was
written/used, restored count, candidates and explanatory note; `newGamePlus`
explains completion/unlock state. `refusal` has `kind`, `message`, `nextStep`.
`technical` retains hashes, planned writes, exact issues and per-value restoration
outcomes for debugging; its internal slot indices can be zero-based.
Absolute input paths are reduced to filenames in reports; relative paths remain.
See the [engine API](web-page.md) for the shared structure and stable kinds, the
[mapping matrix](../overview/mapping-matrix.md) for ownership and diagnostics,
and the [evidence index](../INDEX.md) for what was actually played.

# Changelog

## 1.3.0 — December 3, 2026

Steam on Windows and Steam Cloud are now checked on real machines, and two safety fixes
come from that work. SNES/DS conversions are unchanged.

- **Checked on a Windows PC and through Steam Cloud.** The command and the page give the
  Mac's results on Windows 11. A converted save loaded, played, saved and reloaded in the
  Steam game on Windows, converted back, survived Cloud being switched on again and
  reached a second machine byte for byte. The player guide's
  [import steps](docs/implementation/operator-guide.md#locate-import-and-recover) now say
  what Steam did, including its conflict dialog
  ([record](docs/implementation/m40-windows-cloud-validation.md)). Steam Deck is untested.
- **A refused Steam conversion writes the report it was asked for.** With `--report`, a
  Steam pair refused for an existing output, an output inside the save folder or an
  output on top of an input wrote no report; an SNES/DS pair always did.
- **Output paths: Windows junctions and links into a save folder are refused.** The
  guards that keep outputs out of a Steam save folder and off existing files now see a
  junction, a link whose target is missing, and a link that is itself named inside a
  save folder.
- The project's own checks pass on a standard Windows account, the two SNES/DS command
  paths share one runner, and unused code and data were removed. All 944 release cases
  give the same bytes as 1.2.2.

## 1.2.2 — November 21, 2026

A new look for the browser page and one small reading fix. Conversions are unchanged.

- **New look for the page, "Two Eras".** The page keeps its layout, flow and every
  sentence, and gets a retro surface: a pixel display face (Jersey 15), a time scale under
  the header and along each side, clock dials round the slot numbers, a ringed gate on the
  wire and a pixel pointer that marks the continuing slot and follows keyboard focus.
  Downloads still match the command byte for byte
  ([record](docs/implementation/m49-page-validation.md)). Nothing from the game is used.
- **A file without a saved game no longer shows "New Game+ on the title screen".** The page
  read that from one byte no checksum covers, so a blank save that an emulator filled with
  `FF`, or a file that is not a save, was labelled as unlocked. The label now needs a
  readable saved game in the file.

## 1.2.1 — November 21, 2026

Two fixes for saves that have started New Game+, both found by playing a converted save
from the middle of the story through the ending on each version.

- **New Game+ keeps its restoration file.** A save that started New Game+ after it was
  converted was refused with its own restoration file, because New Game+ restarts the play
  clock. It now converts in both directions: what the new cycle keeps comes back (DS-only
  items and records; DS-only worn gear returns to the bag), and what New Game+ resets is
  left out and counted in the summary. A file written during a New Game+ cycle follows
  the save into a later cycle the same way. Found by the long DS playthrough
  ([record](docs/implementation/m43-ngplus-return-validation.md)).
- **An SNES save in New Game+ shows a finished game on DS.** Its DS result used to hold no
  more movie, Extras and Dojo entries than the destination file, and a clear count of 0,
  because New Game+ restarts the story position those were worked out from. It now gets
  what any completed game sets (the Extras entries every ending unlocks, the full music
  list, the story movies, the main cast's entries and techniques, a clear count of at
  least 1). The Ending Log, ending movies and Magus's entry are not invented: an SNES save
  does not record which ending was seen. Found by the long SNES playthrough.
- The summary's "Moved" line no longer lists an internal name (`ds_history`) on such
  conversions, and the kept row about the destination's DS records says it adds to the
  finished game's Extras.
- **Browser page.** It proposed which game continues by play time, which New Game+
  restarts, so a New Game+ save paired with the save it came from was proposed the wrong
  way round. When any saved game in either file is in New Game+ the page now asks, and it
  no longer preselects a source slot by play time in such a file. Engine notes moved to
  their own block, "About the new copy".

## 1.2.0 — November 19, 2026

This release changes the command, the report and the restoration file name. Nothing
outside the project depended on the old shapes.

- **One command.** `ct-convert SOURCE DESTINATION` works out the direction, the slots
  and the output name, for SNES ↔ DS and (with `--steam-exe`) DS ↔ Steam. Options use
  the player's words: `--keep-destination-story`, `--restoration-file`,
  `--no-restoration-file`, `--preview`, `--report`, `--force`. An existing output is
  refused unless `--force` is given. Research tools moved to
  `python -m saveconv.research_cli`.
- **One result.** The command line, the JSON report and the browser page share one
  summary: what moved, what the destination kept, each loss with item names, whether a
  restoration file was written or used, and refusals with their cause and next step.
  Restoration files are named `<output>.restoration.json`.
- **DS-only state on returns.** DS-only gear unequipped during SNES play returns to the
  bag instead of being lost, and is never duplicated. Saves made inside the Arena of the
  Ages, Lost Sanctum or Dimensional Vortex are refused with a leave-and-save
  instruction; world saves made after leaving a Vortex convert. Lost Sanctum and the
  Vortex open for SNES-origin saves by the game's own rule, and Extras movies are derived.
  The DS clear count returns exactly. DS play time is capped at the game's own 99:59:00.
- **Settings travel.** Battle speed, message speed and the other shared options move
  with the game; button layout and platform-only settings stay the destination's.
- **Techniques.** Unusual technique counts and masks are carried with a warning instead
  of being normalised; impossible ones refuse.
- **Versions.** Eight more USA naming symbols are read. When no SNES version is chosen
  and the names fit one version only, that version is used and the result says so.
- **Keeping the destination's story** now replaces ordinary inventory exactly, like the
  default mode.
- **New browser page**, designed from scratch: the two platforms side by side, the
  transfer drawn between slots, an automatic preview before converting, and what stays
  behind shown on its own side. Built on a documented engine API
  (`docs/implementation/web-page.md`).
- **Removed:** the fingerprint-bound experimental profiles (Cathedral, rescue,
  cat/candy, Silver Points, household, safe v1/v2), superseded by the default modes.
  Release qualification is now 944 cases.

## 1.1.0 — October 28, 2026

- Add bounded `ds-to-steam` and `steam-to-ds` CLI commands using the
  owner's hash-pinned build 11890051 executable to derive the cipher in memory.
  Admit bounded early/sampled saves, qualified worlds through D6, Ocean Palace C3,
  the idle Blackbird CF cell, NG+ and Arena training under the documented gates. No Steam
  support is added to the browser; 1.0.0 artifacts retain their original scope.
- Create fresh encrypted slot files or template-folder copies, preserving
  `meta.bin`, `common.bin`, Resume and other slots. Add dry runs, JSON gate reports,
  guarded return sidecars, and Windows/Proton/Steam Deck import/recovery guidance.
  Default-slot selection and Cloud state are preserved; no installer is added.
- Refuse outputs/reports inside recognizable Steam save roots even in single-file
  mode; check prospective sidecar collisions on dry runs. Check the original DS
  template's story/vehicle admission before reverse writes and require printable
  ASCII names of at most six characters in both directions.

- Preserve restored Arena consumables when capturing the next played-return
  sidecar, and ignore automatically discovered SNES/DS sidecars on the Steam hop.
  Explicit wrong-pair sidecars still refuse; all other binding checks remain.
- Qualify offline Linux/Proton continuation, save/fresh reload and played returns,
  including bounded completed-source New Game+ and the two-step SNES route.
  Online Cloud reconciliation and native Windows/Steam Deck import remain unverified.
- Simplify Steam internals with unchanged recorded outputs and retain persistent
  experimental profile IDs for report/sidecar compatibility.
- The DeSmuME truncated-payload fix, Windows test portability fixes and browser QA
  fixes preceded `v1.0.0` and are retained here, rather than new 1.1.0 changes.

## 1.0.0 — October 26, 2026

- Add Japanese Super Famicom support with explicit SNES version selection, a
  ROM-derived kana codec, same-language Japanese DS transfer, and reported name
  fallback with exact sidecar returns for USA/EU DS. Omitted SNES version assumes
  USA with a warning. Native corpus and runtime evidence are in M36.

- Continue the shared Chrono Trigger campaign between SNES and Nintendo DS in
  either direction, from world-map and save-point saves through the final battle
  (`D6`), including a New Game+ playthrough. Patch one selected destination slot;
  preserve the other slots and unowned bytes.
- Transfer story, location, party, characters, techniques, equipment, resources
  and shared inventory. Keep restorable platform-only values in a JSON sidecar
  for the return trip. Optional profiles retain the destination's story.
- Add the optional `--unlock-new-game-plus` title unlock in both directions and
  automatic forward conversion, gated by source completion proof. It owns only
  the target file title byte and required DS settings checksum; default behavior
  stays byte-identical.
- Add a browser page (`web/`, built by `scripts/build_web.py`) that runs the same
  wheel in the browser with Pyodide: no install, and save files never leave the
  computer. Outputs match the CLI byte for byte.
- Warn on selected source or destination names outside the validated text
  formats, on CLI stderr, in JSON reports and in browser summaries. Refuse a
  DS → SNES destination whose names cannot be read in the chosen `--snes-version`;
  suggest the alternate version when all eight names decode there. Browser file
  controls offer the version choice and use structured signals for the fix.
  Region remains
  unconfirmed; other regions, re-releases, revisions and ROM hacks are unverified.
- Add European DS support from ROM comparison and native corpus/load/play evidence.
  Decode the full 16-byte DS name record and French accents. Preserve a SNES name
  that cannot represent the DS original, report it, and restore the exact name on return.
- Add Japanese DS support from relocated ROM evidence and bilingual native continuation.
  Japanese names keep the USA SNES template spelling with a reported loss and return
  exactly through the sidecar.
- Supported evidence: Chrono Trigger (USA/Japan) on SNES/Super Famicom, Chrono Trigger (USA/Europe)
  (En,Fr) and Chrono Trigger (Japan) (En,Ja) on DS, with raw battery saves; DeSmuME `.dsv` is a forward template
  format. See [declared versions](data/declared_versions.json) for exact hashes
  and qualified emulator versions.
- Complete milestones M1–M36, including Linux/macOS/Windows installed-package CI:
  corpus differential comparisons, load/save/fresh
  reload checks, targeted gameplay through endings and DS-only return trips,
  independent reviews and hardening. The frozen offline release check records
  1,040 passes, zero failures and zero unavailable cases. These byte comparisons
  do not establish every possible gameplay route; see
  [release notes](docs/release-notes-1.0.0.md) for remaining limits.
- Add the MIT license, distribution contents restricted to source and curated
  material, and a CLI version sourced from installed package metadata.
- Keep Steam container and payload work experimental and unsupported: no Steam
  CLI/browser conversion, registered profile or native acceptance evidence.

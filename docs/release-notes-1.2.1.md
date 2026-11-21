# 1.2.1

Released November 21, 2026 (tag `v1.2.1`). The wheel, source archive and `SHA256SUMS`
are attached to the GitHub release; no package index upload.
[Changelog](../CHANGELOG.md) · [Player guide](implementation/operator-guide.md) ·
[1.2.0 notes](release-notes-1.2.0.md)

## Scope

1.2.1 fixes two problems with saves that have started New Game+. The command, the result
structure, the restoration file format and the browser page's design are unchanged from
[1.2.0](release-notes-1.2.0.md). The [browser page](https://chrono-trigger-save-transport.vercel.app)
runs the same engine.

## What changed for a player

- **A save that started New Game+ keeps its restoration file.** In 1.2.0 such a save was
  refused with "The restoration file could not be used. It belongs to a different save or
  slot", because New Game+ restarts the play clock. It now converts in both directions.
  What the game itself keeps across New Game+ comes back (DS-only items and records,
  names, the SNES bag order; DS-only gear that was worn returns to the bag). What New
  Game+ resets is left out (play time, gold, the Blackbird stash, a few DS-only quest
  items, Arena and bonus-area progress), and the summary says how many values that was.
  A file written while already in New Game+ follows the save into a later cycle the
  same way: a play time below the recorded one, with no character's EXP lower, is read
  as a new cycle.
- **An SNES save in New Game+ shows a finished game on DS.** In 1.2.0 its DS result held
  no more movie, Extras and Dojo entries than the destination file, and a clear count
  of 0. It now gets what any completed game sets: the Extras entries every ending
  unlocks, the full music list, the story movies, the main cast's entries and
  techniques, and a clear count of at least 1. The Ending Log, the ending movies and
  Magus's entry stay as the destination had them: an SNES save does not record which
  ending was seen or whether Magus joined.
- The summary's "Moved" line no longer shows an internal name on these conversions.
- **The page asks instead of guessing when New Game+ is involved.** It proposed which
  game continues by play time, which New Game+ restarts, so a New Game+ save paired with
  the save it came from was proposed the wrong way round. If any saved game in either
  file is in New Game+, the page now asks which game you are continuing, and which slot
  when a file has several.

## Evidence

- Both long playthroughs are complete: one converted save per version was played from
  story counter `6C` through the final battle, the ending and into New Game+, with
  nothing wrong in play ([DS](implementation/m43-play-long-ds-validation.md),
  [SNES](implementation/m43-play-long-snes-validation.md)). The two fixes come from
  returning their New Game+ saves.
- The fixes were checked on four real lineages
  ([record](implementation/m43-ngplus-return-validation.md)): both long playthroughs,
  an older DS game finished on SNES, and a first trip onto a fresh DS file. The returned
  SNES save and the returned DS save were each loaded in the emulator: New Game+ opening,
  carried levels and bag, save and reload. The DS Extras menu was compared with a
  DS-played New Game+ save.
- The page's downloads matched the command byte for byte for the New Game+ flows in
  Chromium, Firefox and WebKit ([record](implementation/m49-page-validation.md)).
- Release qualification: 944 frozen cases, all passing with none unavailable; none
  changed. These are byte comparisons, not gameplay.

## Known gaps

- The restoration file check is plausibility, not proof. The game does not number New
  Game+ cycles, so a file written in New Game+ also fits another New Game+ save whose
  characters all have at least the recorded EXP. Keep each file with its save. No real
  save was converted in New Game+ and then played through another ending: that return
  was checked on a stand-in pair and by tests.
- The story movies and main-cast entries assume the first completion played the whole
  story. A game first finished early through the End of Time bucket is credited with
  movies it did not pass.
- The Dojo-list addition was checked by bytes, not in the DS Extras menu. Playing the
  older DS-origin return on DS, keep-destination-story returns across a cycle, and
  finishing the game again from a converted save are unverified.
- Everything listed under known gaps in the [1.2.0 notes](release-notes-1.2.0.md) still
  applies, except the long playthroughs, which are now complete.

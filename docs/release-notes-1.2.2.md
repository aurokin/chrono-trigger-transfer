# 1.2.2

Released November 21, 2026 (tag `v1.2.2`). The wheel, source archive and `SHA256SUMS`
are attached to the GitHub release; no package index upload.
[Changelog](../CHANGELOG.md) · [Player guide](implementation/operator-guide.md) ·
[1.2.1 notes](release-notes-1.2.1.md)

## Scope

1.2.2 gives the [browser page](https://chrono-trigger-save-transport.vercel.app) a new
look and fixes one label. Conversions, the command, the result structure and the
restoration file format are unchanged from [1.2.1](release-notes-1.2.1.md): all 944
release cases give the same bytes.

## What changed for a player

- **The page looks different and works the same.** The design is now "Two Eras": a pixel
  display face for headings, a time scale under the header and along each side, clock
  dials round the slot numbers, a ringed gate on the wire between the two slots (dashed
  amber with a × when a conversion is refused) and a pixel pointer that marks the game
  that continues and follows keyboard focus. The layout, the questions and every sentence
  are the same. Nothing from the game or its publisher is used.
- **A file without a saved game no longer shows "New Game+ on the title screen".** The
  label came from one byte that no checksum covers, so a blank save an emulator had
  filled with `FF`, or a file that is not a save at all, was shown as unlocked. It now
  appears only when the file holds a readable saved game.

## Evidence

- The page's downloads matched the command byte for byte in Chromium, Firefox and WebKit
  for four flows, including a New Game+ save with its restoration file; accessibility
  checks (WCAG 2.2 A and AA) found no violations across the page's states at desktop and
  phone width in both colour schemes; keyboard-only conversions work in all three
  browsers ([record](implementation/m49-page-validation.md)).
- Release qualification: 944 frozen cases, all passing with none unavailable; none
  changed. These are byte comparisons, not gameplay.

## Known gaps

- 1.2.2 has no Linux or Windows test run of its own: the checks ran on macOS only,
  because GitHub did not start the manual CI run. The code differs from 1.2.1, which
  passed on Linux, macOS and Windows, by eight lines in the page's file reader.
- The page is untested on physical phones, Safari itself, screen readers, and for how
  the pixel face renders on Windows and Linux.
- On screens at 1x, centred pixel lines (the direction sentence, Convert) can show a
  one-pixel soft edge.
- The gaps listed for [1.2.1](release-notes-1.2.1.md#known-gaps) still apply.

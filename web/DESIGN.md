# Browser page design: Two Sides

Direction B from the November 16, 2026 design round (M49). The build does not copy this file
into `dist-web/`. Engine contract: [docs/implementation/web-page.md](../docs/implementation/web-page.md).

## Point of view

This is for the player who thinks of the job as moving a game from one console to the other. The
screen shows the two machines side by side, with a wire from the slot that continues to the slot
that is replaced. Whatever cannot cross stays visibly on its own side. Position is the
explanation, so the page needs no step numbers, diagrams, mascots or selling.

## Layout rules that must not erode

- **Platforms never move.** SNES is always on the left and DS always on the right. On phones the
  sides stack with SNES first. Changing direction flips only the arrow and the labels.
- **Shared rows.** Each side is a subgrid of seven rows: name, file, questions, slots 1–3, ledger.
  Slot *n* on one side lines up with slot *n* on the other, so the wire runs between real rows.
- **The wire is measured.** It is an SVG curve from the continuing slot's inner edge to the
  replaced slot's inner edge. It is redrawn on resize, on font load and on every render. A refusal
  breaks it (gap and ×). On phones it becomes a short vertical route in the crossing. The route
  sentence (`DS slot 1 → SNES slot 1`) is real text; the SVG is `aria-hidden`.
- **Things sit next to what they are about.** Losses stay on the source side under "Stays on …".
  Kept rows and options go on the destination side. The SNES version question is on the SNES side
  and the DS version question on the DS side. The restoration file sits with the source. A refusal
  goes beside its slot, question or restoration file. A refusal about the conversion as a whole
  takes Convert's place. A warning without an action goes under the file line of the side its
  `subject` names; only warnings with `subject: null` stay above Convert.
- **Questions show what the engine assumed.** While the engine assumes an answer (USA SNES, from a
  version signal with reason `assumed_version`), that answer is shown selected, because it is
  what the preview used. Choosing the other answer sends it explicitly and re-runs the preview.
- **The preview is the eligibility check.** The page previews every selected pair, including a
  slot whose inspection check already fails; the preview's refusal carries the same message and
  next step as that check.
- **Converted, the questions row stays empty.** "Your new files" sits on the destination side
  under the slots, above "Next", so it never stretches the shared row above the slots and the
  original side has no empty band.
- **DOM order is visual order on every width:** SNES side, crossing, DS side, commit. Within a
  side the order is the task: file, question, slots, ledger. Focus moves forward after a file is
  read, and to "Your new files" after converting.
- **Which game continues is the page's proposal, never the engine's.** Only one file with a saved
  game: that file continues. Otherwise the file whose furthest saved game has the longer play
  time continues. The page asks "Which game do you want to keep playing?" instead when the times
  are equal or unknown, when the story counter disagrees with play time, or when any saved game
  in either file is in New Game+ (inspection `newGamePlus`). New Game+ restarts the play clock
  and the story counter, so a save past the ending looks younger than the mid-story save it came
  from. The page never gives a play-time reason for a pair that involves New Game+.
- **The same rule picks the source slot.** Within a file, the page preselects the only saved game,
  or the one with the longest play time when none of them is in New Game+. With several saved
  games and any in New Game+, nothing is preselected: the page asks which one continues, says
  why, and previews only after the answer. Answering the direction question moves focus to that
  slot question, or to the direction sentence when the slot is already settled.
- **Notes are about the new copy.** Engine `notes[]` (DS bonus areas, the Extras of a finished
  game) sit on the destination side under "About the new copy", above "Kept from this save",
  because they describe what the new copy shows, not what it keeps. The restoration note,
  including the sentence about values left out after New Game+, stays with the restoration file
  on the source side; a refused restoration file is refused there too.
- **Ask as little as possible.** A control appears only when the engine returns an action for it
  or the inspection shows a real choice (several usable slots). Optional choices (keep this
  save's story, New Game+ unlock, restoration file) stay secondary, in the place they affect.
- **Engine sentences are verbatim.** Use `what`, `text`, `message`, `nextStep`, `note`,
  `output.loadInstruction` (the "Next" line) and
  inspection `problems`/`detail` exactly as supplied, with `white-space: pre-line`. Never
  paraphrase a rule. Everything the page writes itself is in the copy table below and in `COPY`
  in `app.js`.

## Type

- **Barlow Condensed 700** (OFL 1.1, self-hosted, about 20 KB): platform names, slot numerals,
  section labels in capitals, the wire label. It is a display face only, never body text.
- **Sides Sans** (Source Sans 3 subset to weights 400–700 and renamed, as the licence's reserved
  font name requires; about 25 KB) for everything else.
- **System monospace** with tabular figures for slot stats and item counts.
- Names outside the subset (Japanese kana, rare accents) fall back to system fonts. Party names
  are bold body text, so the fallback still looks intended.

## Colour

| Token | Light | Dark | Use |
|---|---|---|---|
| `--page` | `#f6f4ef` | `#121211` | Page, crossing |
| `--ink` | `#1b1a17` | `#eeeae2` | Text, wire, selected outlines |
| `--mute` | `#55504a` | `#b0a99d` | Secondary text (5.4:1 or better on every surface) |
| `--snes` | `#ebe3d2` | `#2a251e` | SNES side (stone) |
| `--ds` | `#dbe4e1` | `#1b2426` | DS side (grey-green) |
| `--slot` | `#fbfaf7` | `#36322b` (DS `#29353a`) | Slot cards |
| `--edge` | `#6d675c` | `#978f82` | Choosable slot edge, empty slots (3:1 or better) |
| `--stay` | `#7f4306` | `#f0b064` | "Does not cross": losses heading, refusals, broken wire |

The two side tones say only "which side". Amber says only "does not cross". The state of a slot is
carried by its outline, not by colour: heavy solid = continues or new, heavy dashed = will be
replaced, amber with hatch plus a text tag = blocked. Forced-colours mode keeps the shapes.

## Copy table (page-authored strings)

`{SNES}`/`{DS}` stand for the short platform names; `{n}`, `{name}`, `{size}` are values.

| Where | Text |
|---|---|
| Title | Chrono Trigger Save Transport |
| Header, ready | Runs in this tab. Your saves are never uploaded. |
| Header, loading | Getting the converter ready in this tab: Python runtime (about 14 MB on the first visit). / …: converter package. |
| Engine did not load | The converter could not start in this tab. · Your files are still here. Check the connection, then try again. · Try again |
| Engine call threw | The converter stopped with an internal error. · This is a fault in the converter, not in your files. Your files are still here. · Technical detail · Try again |
| Side names | SNES / Nintendo DS |
| Side subtitles | or Super Famicom / USA, Europe or Japan / The game you're continuing / Continues here / Your original file / New copy, ready to load |
| Empty side | A .srm battery save / A .sav battery save, or a DeSmuME .dsv · Choose SNES save / Choose DS save |
| Drop hint | Or drop both files anywhere on this page. Each goes to its own side. |
| Drop veil | Drop to read the files in this tab |
| File line | battery save / DeSmuME .dsv · 1 saved game / {n} saved games · New Game+ on the title screen · Choose another file · Remove · made from {name} |
| Wrong side | {name} is a {DS} save, so it is on the {DS} side. |
| Unreadable file | This file can't be read |
| First visit | Save first: In the game you want to keep playing, save on the world map or at a save point, then close the game. · Both sides need a save: The other platform's file needs a normal save in the slot that will be replaced. How far it is in the story does not matter. · Battery saves only: Emulator save states do not work. The page makes a new copy; your files are not changed. |
| Direction question | Which game do you want to keep playing? · Both files have saved games, and this page can't tell which one you are playing now. / (a saved game in New Game+) Both files have saved games. New Game+ starts the play time again, so play time can't show which one you are playing now. · The SNES game / The DS game |
| Direction sentence | Continuing your {DS} game on the {SNES}. · (done) Your {DS} game now continues on the {SNES}. |
| Why this direction | This page chose the direction: only the {DS} file has a saved game. / …: the {DS} file has the longer play time. |
| Reverse | Reverse (accessible name: Reverse: continue the {SNES} game on the {DS} instead) |
| Wire | {DS} slot {n} → {SNES} slot {n} · Can't cross yet · Now in slot {n} |
| Slot questions | {n} saved games in this file. Which one are you continuing? · (nothing preselected) New Game+ starts the play time again, so this page did not choose one. · Which slot should the new copy replace? · (above Convert until answered) Choose the saved game you are continuing to see what moves. |
| Slot tags | Finished game · New Game+ · Continues on the {SNES} · Replaced in the new copy · Can't be converted yet · Continued on the {SNES} · New: load this slot · Unchanged · world map · save point |
| SNES version | Which SNES game is this save from? · USA SNES / Japanese Super Famicom |
| DS version | Which DS game will you play this on? · Japanese DS / USA or Europe DS |
| Refusal | Can't convert this yet · Choose another slot · Choose restoration file · Remove restoration file |
| Restoration file | Restoration file · None added. Add the one from this game's earlier trip, if it had one. · Added: {name} · Add restoration file |
| Ledgers | Stays on {DS} · About the new copy · Kept from this save · Returns with the restoration file · Does not come back · {n} kinds, {n} in all |
| Warnings | Before you convert (above Convert for `subject: null`; under the file line for a source or destination warning) |
| Commit | Moves across · Moved across · Checking what moves… · Convert · Converting… · Makes a new file, {name}. Your files are not changed. · Not ready to convert: see "Can't convert this yet". |
| Options | Other choices · Unlock New Game+ on this file's title screen · Keep this save's story and location: Keeps its story, location and available party. Items are still replaced. |
| Downloads | Your new files · New {SNES} save · {size} · Restoration file · {size} · Download save · Download restoration file · Both of your original files are unchanged. |
| Restoration explanation | The restoration file holds what the {SNES} save cannot store. Keep it with the new save. When you bring this game back to the {DS}, add it here and what stayed behind returns. |
| Return trip | To come back: choose the {SNES} save you played on, a {DS} save to continue on, and add this restoration file. |
| Result | Next (the sentence under it is `output.loadInstruction`) · Full summary, as the command-line tool prints it · Download detailed report (JSON) · Change choices · Start over |
| Announcements (screen readers) | {SNES} save read: {n} saved games. · Preview updated. · Can't convert this yet. {message} · Converted. Download the new save and the restoration file. / Converted. Download the new save. |
| Footer | Fan-made and unofficial. Not affiliated with or endorsed by Square Enix. · Steam (PC) saves are converted with the command-line tool only. · Version {n} |

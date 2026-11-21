# Browser page design: Two Eras

The layout is direction B, "Two Sides", from the November 16, 2026 design round (M49). The surface
is direction C, "Two Eras", from the November 21 round (WD11), with direction A's pixel pointer,
built in WD12. The build does not copy this file into `dist-web/`. Engine contract:
[docs/implementation/web-page.md](../docs/implementation/web-page.md).

## Point of view

This is for the player who thinks of the job as moving a game from one console to the other. The
screen shows the two machines side by side, with a wire from the slot that continues to the slot
that is replaced. Whatever cannot cross stays visibly on its own side. Position is the
explanation, so the page needs no step numbers, diagrams, mascots or selling.

The surface says where this happens: two eras on one timeline, joined by a gate. It should feel
like it belongs to a 16-bit era time-travel role-playing game and still read as a well-made page
from this decade. Every shape is drawn for this page in CSS or SVG. Nothing comes from the game or
its publisher: no sprites, portraits, logos, screenshots, music, tiles or lookalike fonts, no
character or place, no gloved-hand cursor, no blue gradient menu windows and no pendulum. When an
ornament is in doubt, it stays out.

## Layout rules that must not erode

- **Platforms never move.** SNES is always on the left and DS always on the right. On phones the
  sides stack with SNES first. Changing direction flips only the arrow and the labels.
- **Shared rows.** Each side is a subgrid of seven rows: name, file, questions, slots 1–3, ledger.
  Slot *n* on one side lines up with slot *n* on the other, so the wire runs between real rows.
- **The wire is measured.** It is an SVG curve from the continuing slot's inner edge to the
  replaced slot's inner edge, through the gate at its midpoint. It is redrawn on resize, on font
  load and on every render. A refusal breaks it (gap and ×) and closes the gate. On phones it
  becomes a short vertical route in the crossing with the gate on it. The route sentence
  (`DS slot 1 → SNES slot 1`) is real text; the SVG and the gate are `aria-hidden` decoration.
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

- **Jersey 15** (OFL 1.1, self-hosted, about 14 KB): the title, platform names, slot numerals,
  section headings, the direction sentence and question, Convert, the wire label and route, the
  first-visit headings, the drop veil. It is a pixel face for display only: never paragraphs,
  never an engine sentence, never names, stats or tags.
- **Its grid.** Jersey 15 has 27 pixels to the em (1350 units, 50 a pixel), so it is set only at
  `--px1` 27 px or `--px2` 54 px: each of its pixels then covers one or two whole screen pixels at
  1x. Line heights are 27 px or 54 px and letter spacing is whole pixels, so baselines and stems
  land on the grid. No other size; a heading that needs to be smaller is set in Sides Sans
  instead. These sizes are in px on purpose: browser zoom still scales them.
- **Sides Sans** (Source Sans 3 subset to weights 400–700 and renamed, as the licence's reserved
  font name requires; about 25 KB) for everything that is read: engine sentences, hints, names,
  buttons, tags and markers (tags and markers in bold capitals with wide tracking).
- **System monospace** with tabular figures for slot stats and item counts.
- Names outside the subsets fall back to system fonts: Japanese kana to the system Japanese face
  (Hiragino Sans on macOS, Yu Gothic or Meiryo on Windows, Noto Sans CJK on Android and Linux),
  accented Latin stays in Sides Sans. Party names are bold body text, never pixel type, so the
  fallback still looks intended. Jersey 15 has no arrows; the "→" in the wire label falls back.

## Colour

| Token | Light | Dark | Use |
|---|---|---|---|
| `--page` | `#f4efe4` | `#0f0e1c` | Page, crossing, header, footer |
| `--ink` | `#1c1a24` | `#f3eee2` | Text, wire, pointer, focus ring, selected outlines |
| `--mute` | `#4d4856` | `#c0b9cd` | Secondary text (6.4:1 or better on every surface) |
| `--snes` | `#ece0cb` | `#241a26` | SNES era (sand / dusk) |
| `--ds` | `#dce5ee` | `#112230` | DS era (sky / pre-dawn) |
| `--slot`, `--slot-ds` | `#fcf8f0`, `#f6f9fc` | `#35283b`, `#1b3446` | Slot cards and answer chips on each side |
| `--edge` | `#6f6878` | `#998fab` | Choosable slot edge, empty slots (4:1 or better) |
| `--rule` | `#bfb5a3` | `#4a4059` | Ledger rules (decoration) |
| `--tick`, `--tick-ds` | `#8f8576`, `#7d8796` | `#7d6f84`, `#5f7a91` | Ruler and dial ticks (decoration) |
| `--gate-1`, `--gate-2` | `#5a3fb0`, `#13806f` | `#b9a7ff`, `#7fe0d0` | The gate's rings, the title clock |
| `--stay` | `#8a4100` | `#ffb257` | "Does not cross": losses heading, refusals, broken wire, closed gate |

The two era tones say only "which side". Violet and teal say only "the gate". Amber says only
"does not cross" (5.67:1 at worst, on the light SNES side). The pointer and the focus ring are
ink (13:1 or better on every surface they sit on). The state of a slot is carried by its outline,
not by colour: heavy solid = continues or new, heavy dashed = will be replaced, amber with hatch
plus a text tag = blocked. Forced-colours mode keeps the shapes and drops the decoration.

## Ornaments and what they may mean

- **Rulers.** The header carries a time scale and each era a ruler of ticks on its inner edge,
  facing the crossing; the first-visit notes hang from the same scale. They mean "time" and
  nothing else: never progress, never a count, never a control, never a state.
- **Dials.** Every slot numeral sits in a dial of twelve ticks. The ticks darken (ink) on the
  slot that continues, is replaced or is new, and turn amber on a blocked slot, but only as an
  echo of the outline: a dial never carries a state on its own and is never clickable by itself.
- **The gate.** Three rings at the wire's midpoint: violet, teal, a dotted inner ring. Pending
  (preview running): dotted. Refused: dashed amber, inner ring gone, × in the gap. Before the
  page knows the direction and the saved game, a closed gate (two plain rings, no wire) stands in
  the crossing. It marks the crossing only: never a button, a loading sign or a success badge.
  It is a generic shape of this page's own; it must not drift toward the game's own portal.
- **The pointer.** A drawn 5 × 9 pixel triangle at 2 px a pixel, in ink. At rest it marks the
  slot whose outline says it continues (the new slot once converted); a blocked slot gets none.
  When a control has keyboard focus, the one pointer moves beside that control instead (slots,
  answer chips, checkboxes, buttons, disclosure summaries, footer links). It sits outside the
  3 px focus ring and never replaces it or the slot outlines. On wide screens a DS slot takes it
  on its outer edge, mirrored, so it never meets the wire; at 390 px it is always on the left,
  in the side's padding. With motion allowed it nudges once (2 px) when it arrives; under
  reduced motion it is still. In forced colours it is drawn in `CanvasText`.
- **The hourglass.** A drawn pixel hourglass beside "Getting the converter ready…", "Checking
  what moves…" and "Converting…". It turns over in one step every 0.8 s while the converter
  works, and is still under reduced motion. It means only "the converter is working".
- **The clock** before the title, in gate violet. Decoration only.
- **Motion** is small and ends: the wire fades in, the rings open once, the pointer nudges once.
  Only the hourglass repeats, and only while the converter works. Under
  `prefers-reduced-motion: reduce` nothing moves.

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

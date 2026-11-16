# Browser page design

The page lets a player continue a Chrono Trigger playthrough on the other version
(SNES or Super Famicom ↔ Nintendo DS) without installing anything. It is a static page: HTML, one
stylesheet, one script, and the converter running in the browser through the engine
contract (`window.SaveEngine`). Saves are read into memory and results are offered as
downloads; nothing is uploaded.

Files: `index.html` (structure and static copy), `help.html` (the help page shipped with
the site), `styles.css` (all visuals, both pages), `app.js` (state, rendering, engine
calls), `mock-engine.js` (fake engine for design review), `assets/site-links.js` (outside
links, configured in one place), `assets/favicon.svg`. No framework, no web fonts, no
third-party requests of its own.

Preview locally: `cd web && python3 -m http.server 8731`, then open
`http://127.0.0.1:8731/index.html?mock=1`. The preview banner has buttons that load
sample files for every state.

## Principles

1. **One screen, three steps.** Choose saves → convert → download and check. Every step
   stays visible; nothing is hidden behind a wizard.
2. **Say what will happen before it happens.** A plan sentence above the Convert button
   names the slots and files in plain words.
3. **Never surprise the player about their files.** Inputs are never changed, the output
   is a new download, and the slot that gets replaced is always named before converting
   (chosen for the player only when it is the only one that can be used, and then said so).
6. **Ask only what changes the outcome.** A question whose answers convert alike becomes a
   stated assumption; a choice the page can make from the engine's evidence is made and said,
   and stays overridable (round 8).
4. **Explain every refusal where it happens.** An unusable slot says why on its own card;
   a missing step is named next to the button; a refusal shows the converter's plain
   message first and the technical detail behind a disclosure.
5. **Calm, not clever.** The time-travel theme lives in the masthead art, the step
   timeline and the brass/indigo palette. The controls stay ordinary.

## Flow

```
Masthead (what it is, three assurances)
Engine status (loading → ready, or error)
1 Choose your saves
   [Continue from]  →  [Continue on]       each: drop/pick → file card → game version (or a quiet
                                           version line) → 3 slot cards
   Swap files; same-version error below the pair
2 Convert
   New Game+ title offer (only when it would take effect)
   More options (collapsed): keep destination story · unlock New Game+ (when not offered above) ·
                             restoration file
   Plan sentence / "Still needed: …"        [Convert to DS|SNES]
3 Result (appears after converting; focus moves to its heading)
   Success: download save · restoration file callout · what moved + what stayed · what
            couldn't move · notes · check it in the game · technical report · convert another
   Failure: plain message · "Nothing was written" · technical detail · convert another
Footer: help page, validated versions, project link (when configured), non-affiliation,
        MIT license (help page), version (from the build manifest; see Help page and outside links)
```

The direction is never asked for: it follows from the two files' platforms (shown as
"SNES → DS" between the panels). "Swap files" fixes files put in the wrong boxes.

## States

| Area | State | What the player sees |
|---|---|---|
| Engine | loading | Status card with a slow progress bar: "Getting the converter ready. The first visit takes a few seconds; you can choose your files now." Stage text changes once to "Almost ready: setting up the converter." |
| Engine | ready | The card collapses to one muted line with a green dot: "Converter ready. Everything runs here on your computer." |
| Engine | error | Red card: cannot start, check the connection, reload; saves are never sent anywhere. "Technical detail" disclosure with the error. Also used when `engine.js` is missing. |
| Panel | empty | Dashed drop zone: "Choose a save file or drop it here", accepted extensions. |
| Panel | picked while loading | File card with a "Reading…" badge and three skeleton slot cards: "The slots appear as soon as the converter is ready." Inspection starts automatically when the engine is ready. |
| Panel | read | Platform badge (SNES / DS, plus "DeSmuME .dsv"), file name, Change; the game version choice or a quiet version line (see Game version); three slot cards and a summary ("1 of 3 slots can be used.", or "Only slot 1 can be continued from, so it is chosen."). |
| Panel | wrong type | "Not a save file. Choose a file ending in .srm (SNES), .sav or .dsv (DS)." Checked before the engine is involved. |
| Panel | unreadable | "Can't use this file." + the engine's `error`. |
| Pair | same version | Under both panels: "Both files are SNES saves. The save to continue on must come from the other version (DS)." Convert stays unavailable. |
| Slot | usable | Slot number, place (World map / Save point), party with initial marks, Level, Time, Chapter (when known), flags "New Game+", "Finished the game". Radio check top right. |
| Slot | only one usable | Chosen for the player in either box. Source note: "Only slot 1 can be continued from, so it is chosen." Destination note: "Only slot 1 holds a save, so it is chosen. It is replaced in the new copy; your file stays as it is." With several usable slots the destination note is "2 of 3 slots can be used. The slot you choose is replaced in the new copy; your file stays as it is." |
| Slot | selected | Brass border, tinted background, filled check. |
| Slot | vacant | `state` "empty" or "invalid": a quiet card (light dashed border, muted text, "–" mark, no error colour). "Empty." / "No usable save in this slot (never saved, or unreadable)."; in the destination panel both add "To use it, make a normal in-game save here first." A slot that was simply never saved is ordinary, so it never reads as damage. |
| Slot | unusable | A saved slot that can't be continued from: dashed border, red ✕ and a reason: "Not saved on the world map or at a save point. Load it in the game, save at one of those, then choose the file again." or else the engine's admission `problems`: distinct problems only, the first one with a count of the rest ("… 172 more problems like it.", a damaged bag reports one per entry). The admission is `keepStorySource` while "Keep the destination's story" is on (v2 engines), otherwise `campaignSource`. |
| Convert | not ready | Button looks unavailable (`aria-disabled`, dashed) and the plan lists what is missing: "Still needed: the save to continue on and a slot to put the playthrough in." (or "the DS version of chrono-ds.sav" while the DS question is unanswered). Pressing it moves focus to the first missing control. |
| Convert | waiting | "Waiting for the converter to read chrono.srm." or "Everything is chosen. Waiting for the converter to finish getting ready…" |
| Convert | ready | "Continue **slot 1** of chrono.srm (USA) on the DS version, in **slot 1** of chrono-ds.sav. You'll get a new copy to download; your files stay as they are." plus chosen options. The version in brackets appears for every SNES file ("Japan, Super Famicom" for a Japanese SNES save) and for a DS file whose version decides something ("(Japan)" for a slot set to Japanese, "(USA or Europe)" or "(Japan)" as answered). Button "Convert to DS". |
| Convert | busy | Spinner, "Converting…", file inputs and options disabled. |
| Result | success | See below. |
| Result | refusal | "This save couldn't be converted", the engine's `error`, "Nothing was written, and your files are unchanged.", `detail` under "Technical detail". The engine's `error` is the main message for every cause it names (a save inside a DS-only area, an off-point save, inconsistent technique data, unreadable names, a restoration file that can't be used with its reason); its generic "The conversion could not be completed…" is only its fallback. The page never rewrites it. A restoration file that doesn't belong to the save is a refusal too (the engine passes it as `--sidecar-in`). Wrong version: see "Version refusals" under Game version. |
| Any | input changed after a result | The result disappears (its download links are revoked) so a stale file can't be downloaded for different settings. |

### Success result

- Title "Ready to continue on DS" and one sentence naming the new file's slot and source.
- **Your converted save** card: "A new copy of your save file, ready to put in place of the
  old one.", primary "Download converted save", file name and size.
- When a restoration file was produced, a brass card beside it: "Also download the
  restoration file". It lists `summary.sidecarHolds` under "It keeps what the SNES version
  has no place for:" (the engine now labels SNES bag order as such, not "Other values…").
  A list longer than seven shows six and keeps the rest behind "Show N more". With no list
  (v1 engine, or an empty list) it says "It keeps details the SNES version has no place
  for." Then: "Keep it in the same folder as the converted save. If you bring this
  playthrough back to DS, add it under 'More options' and those details are put back."
- **What moved**: chips from `summary.transferred`, labelled (all documented keys; an
  unknown key is shown capitalized with spaces for underscores). "Story and events" comes
  first; the rest keep the engine's order. The engine leaves `names` out when the names were
  kept from the destination (`keptNames`), so the chip appears only when names moved.

  | Key | Label | Why this wording |
  |---|---|---|
  | `story` | Story and events | Campaign only. Not "Story and location": `progress` already names the location. |
  | `names` | Character and Epoch names | |
  | `resources` | Gold and save count | |
  | `party` | Party | |
  | `characters` | Character stats and equipment | |
  | `inventory` | Items | |
  | `progress` | Play time and location; "Play time" with the destination's story kept (`keptDestinationStory`, else the request) | The default profile writes only the timer. |
  | `options` | Game settings: battle and message speed, battle mode, cursor memory, window background | M46: these come from the source; the button layout does not. |
  | `techs` | Learned techniques | |
  | `ds_history` | Restored DS history | Only on a return trip with a restoration file. |
- **What stayed from chrono-ds.sav** (same card, under the chips), from the summary and
  the direction, as the CLI's "Kept from the destination" line: "Its story: chapter, place
  and party members" (`keptDestinationStory`); "Its own names in place of yours (the
  restoration file keeps yours)" (`keptNames`); on DS, "Its DS-only content: Arena of the
  Ages, Lost Sanctum and Extras" unless a restoration file was applied
  (`sidecarUsed.status`); always "Its button layout and the settings only the DS version
  has". The other slots are already in the lede.
- **What couldn't move**: `summary.losses`, one line per `what` (the engine sends one loss
  per item or name with the same `what`), each detail once. When every detail of a group
  reads "Name (0x201B): reason" with one reason (the engine's item format, which the CLI
  reads the same way), the reason shows once and the names follow on an "Items:" line, with
  repeats counted ("Master's Crown (2)") and more than seven kept behind "Show N more".
  Other groups with several details list them (DS records, Arena, Lost Sanctum / Vortex
  progress, as sent). No "(8 times)" counts: the count added nothing and, next to the old
  wording, said something false. Empty: "Nothing. Everything moved has a place in the DS
  version.", or, when a restoration file was produced, "Nothing. What the SNES version has
  no place for is kept in the restoration file."
- **Notes** (only when there are any): each warning's plain `text`, with its `detail` under
  a "Technical detail" disclosure (v2 `{text, detail}`; v1 strings show as text only). The
  engine's name warning can't say which file it means; when its detail names an SNES file read
  in that version, the page's version hint replaces the text (one voice, not two);
  New Game+ outcome when requested; "“New Game +” stays off on the new copy's title screen."
  when `newGamePlusNotCarried` is set (the engine's CLI-worded sentence goes under Technical
  detail); restoration file used / not used with its reason; last, when `restorationNote` is
  set: "No restoration file was used. If this playthrough was on the DS version before, add
  the restoration file from that earlier conversion under “More options” and convert again."
- **Check it in the game**: back up the file being replaced and put the new one in its
  place; load slot N; check chapter, place, party, equipment and items; save normally and
  reload; keep originals for a while. Below it: "Not sure where the save file goes? See
  replacing the save file in an emulator" (help page).
- "Download the technical report (JSON) — useful if you report a problem."
- "Convert another save" resets the page and returns focus to step 1.

Layout (desktop): one six-column grid. With a restoration file the save card and "What
moved" stack on the left and the restoration card spans both rows on the right, so
neither side leaves a hole; "What couldn't move" and "Notes" share the next row (or
"What couldn't move" spans it alone). Without one, the save card is one wide row (text
left, button right) and the three summaries share a row. At 52rem and below everything
stacks in document order, which is also the reading and tab order.

## Options

Collapsed by default under "More options — Most players don't need these". When closed,
a brass "N selected" count shows that something inside is on.

- **Keep the destination's story** → `keepDestinationStory`. Help text explains the
  normal behavior (whole playthrough moves) against this one (characters, levels,
  techniques, equipment, items and gold move; the destination keeps its chapter, place and
  party members). Turning it on or off re-checks the source slots against
  `keepStorySource` (v2) and rebuilds their cards; a chosen slot that stops being usable
  is unchosen, and a single usable slot is preselected.
- **Unlock "New Game +" on the title screen** → `unlockNewGamePlus`. One checkbox in two
  places. When the chosen source slot's `completionProven` is true and the destination's
  `titleNewGamePlusUnlocked` is false, it moves out of More options into a brass box just
  above them, labelled "Also unlock “New Game +” on the title screen", with its consequence:
  "Slot 1 of smoke-save.sav has finished the game, but locked.srm doesn't offer “New Game +”
  on its title screen yet. Tick this to add it to the new copy's title screen. The title
  screen belongs to the whole file, not to slot 1, and the other slots' saves stay as they
  are. Your playthrough's own New Game+ progress moves either way." It is never ticked for
  the player (the converter doesn't unlock by itself either). A visually hidden polite
  status says once that the choice appeared. Otherwise it stays in More options with the
  old help text and a note when it will have no effect (not finished, unproven, or already
  shown); the engine's `newGamePlus.reason` is reported in the result. The options count
  leaves it out while it is shown above.
- **Restoration file, for a return trip** → `sidecar`. Explains where the file came from
  (`.saveconv.sidecar.json`, saved alongside an earlier conversion). Dropping a `.json`
  file on either save panel also attaches it here and opens the options.

## Game version

An SNES save is byte-for-byte the same whether the USA game or the Japanese Super Famicom
game wrote it, and the version decides how its names are read (the same bytes are Latin
letters in one and kana in the other). The converter can't tell; the player can. The DS
versions share a format, and the version of the DS save being continued on only decides
which names it can show (kana only on the Japanese DS).

**Where it lives.** In each panel, between the file card and the slots, because it belongs to
the file and changes how its slots read. A version travels with its file when the files are
swapped.

- **SNES file** (either box): fieldset "Which version is this save from?", hint "An SNES save
  doesn't record it, and it decides how names are read. More about versions." (help page).
  Two radio cards: **USA** / SNES and **Japan** / Super Famicom.
- **DS file, as the save to continue on** (round 8). USA and Europe convert alike, and the
  Japanese DS differs only in showing kana names, so the question is asked only when it
  changes the outcome. The page reads the chosen destination slot's
  `versionCheck.dsLanguage` and `dsVersionRequiredForKana`:
  - **Slot set to Japanese** (only the Japanese DS has it): no question; a quiet line under
    the file card, "Japanese DS version: slot 1 is set to Japanese, which only that version
    has.", and `version: "japan"` is sent.
  - **Kana coming in** (the source is an SNES save read as Japan, so its names are kana) and
    the slot may be any version: fieldset "Which DS version is this save from?", hint "Your
    names are in kana, which only the Japanese DS version can show. This decides whether they
    move." Two radio cards, none preselected: **Japan** "Your kana names move in" and **USA
    or Europe** "It keeps its own names; the restoration file keeps yours". Until answered,
    the plan says "Still needed: the DS version of chrono-ds.sav." (the converter refuses
    this case without a version too).
  - **Otherwise** the version changes nothing (verified: Latin names into a Japanese DS
    slot set to English give identical bytes as USA, Europe and Japan): a quiet line "Any DS
    version: USA, European and Japanese DS saves take these names the same way." and
    `version: "usa"` is sent, as the CLI assumes.
  - Before a slot is chosen: nothing. Engines without `dsLanguage` keep the old three-way
    choice (USA / Europe / Japan).
- **DS file, as the save to continue from**: no choice; nothing depends on it.

**SNES default** (round 8). Each saved slot's `versionCheck.readableVersions` says which
versions read all its names; the page intersects it over the usable slots. When exactly one
version reads them, the file is read in that version from the start (the page asks the
engine again) and the hint says so: "Only the Japanese Super Famicom version reads every name
in this save, so it is chosen. If the save is from the USA SNES version, choose USA." The
choice stays visible and overridable; once the player changes it, the page never changes it
again. When both versions read them (most USA saves): USA, hint "Both versions read the names
in this save. Choose the one that shows the names you gave." The hint names the slots when
some saved slots aren't usable ("in slot 1"). Without the field (older engines), USA and the
old hint. The page always sends the version of every SNES file, so the engine's "USA is
assumed" warning never appears with this page.

**Seeing the difference.** The page reads an SNES file in both versions (`inspect` with
`snesVersion`), the chosen one first. When the two readings of a slot's party differ, each
card shows its reading: "N!a" under USA and "いロノ" under Japan, from the chosen slot or else
the first saved one. Players recognise the names they typed, so this is the main way to
choose. A change switches to the stored reading at once (or reads again if it is missing),
rebuilds the slot cards, keeps the chosen slot if it is still usable and announces "Reading
kana-opening.srm as the Japanese Super Famicom version. 1 of 3 slots can be used."

**Nudges** (brass note under the cards, polite live region):
- **Names don't fit the chosen version**, from each saved slot's `versionCheck.signals` (the
  engine checks all seven names and the Epoch, not just the party; a `name_encoding` signal
  names the version that reads every name in `suggestedVersion`, or null): "Some names in
  slot 1 can't be read as the USA SNES version. If this save is from the Japanese Super
  Famicom, choose Japan." (or the reverse). It names the slots concerned ("slots 1 and 2";
  "this save" when every saved slot of several fails). With no suggested version: "… can't be
  read as either SNES version. Check that this is an in-game save from a supported version."
  The real kana-opening save needs this: its party "いロノ" reads as a plausible "N!a" in USA;
  only the other names show the mismatch. The wording follows the engine's `problems` text
  but uses the page's contractions and choice names; no engine text is parsed. Fallbacks for
  older engines: `versionCheck.ok` without signals (the other version is assumed to fit until
  its own reading fails too), and without `versionCheck` the party names the engine couldn't
  read (`<0xE5>`, shown as "�").
- **On the SNES save to continue on** the converter refuses to write into a slot whose names it
  can't read (a wrong version garbles names in the game), so the nudge says so before
  Convert: "Some names in slot 1 can't be read as the USA SNES version, so the converter won't
  write into that slot. If this save is from the Japanese Super Famicom, choose Japan." ("into
  those slots", "into it" for the whole save). A source's clue stops the conversion only under
  some profiles, so its nudge doesn't promise that.
- **DS names unreadable** (a DS file has no version choice, so the note sits under the file
  card): "Some names in slot 1 can't be read as DS text. Check that this is an in-game save
  from a supported DS version." On a DS save to continue on it joins the version note.
- The note shows on either box.
- On the save to continue on, when the chosen source slot's party names can't be shown by the
  destination's version: kana into a USA/European DS (only with the old three-way choice; the
  DS question says it now) or a USA SNES ("Your names are in
  Japanese, which only the Japanese DS version can show. On this version the slot keeps its
  own names in their place, and the restoration file keeps yours."), or Latin letters into a
  Japanese Super Famicom ("The Super Famicom version has no Latin letters for names, so …").
  Party names only, by Unicode script, so it is advice; the result's losses are the record.

**Version refusals.** A version refusal carries its signal on the result (`kind: "version"`,
`role`, `platform`, `chosenVersion`, `suggestedVersion`, `reason`). The page reads only those
fields; it never matches the engine's wording.
- **Which file.** The engine's `error` says "this save", so the page puts the file first:
  "**kana-opening.srm** (the save to continue on): The names in this save look like they are
  from the Japanese Super Famicom version. Choose 'Japan · Super Famicom' for this file and try
  again." The message itself is the engine's, so there is one voice.
- **Which panel.** That file's panel turns to the refusal colour (red panel border; its name
  note, which says the same thing in the page's words, turns red) until the result clears. A
  destination refusal is therefore shown on the destination panel, next to the radios that fix it.
- **One click.** With a `suggestedVersion` (and the file still shown and read in
  `chosenVersion`), a primary button with the engine's words: **Choose Japan · Super Famicom
  for kana-opening.srm**. It switches that file's version (the result clears, as after any
  change), keeps the chosen slot if still usable, announces the new reading and moves focus to
  the newly chosen radio in that file's panel; the player converts again. It works the same
  for the save to continue from and the save to continue on.
- **No suggestion** (no SNES version reads every name, or a DS file): no button. The engine's
  plain guidance stands ("The names in this save could not be read in the selected version.
  Check its version and save again in a supported game."), and the marked panel's note says
  "can't be read as either SNES version".
- Refusals without `kind` (older engines' generic message, concrete slot/checksum/story/
  restoration errors) are shown as sent, with no file prefix or button.

**Version warnings on success.** A warning whose fields say `kind: "version"`, `reason:
"name_encoding"` is replaced by the page's sentence naming the file: "kana-opening.srm is set to
the USA SNES version, but some of its names don't fit it. If it comes from the Japanese Super
Famicom, choose Japan under the file and convert again." (or "Some names in chrono-ds.sav can't
be read as DS text. …", or "… can't be read as either SNES version. …"). The engine's technical
detail stays under it. Other warnings, including an assumed USA reading, show the engine's
`text`.

**Accessibility.** Native radios in a fieldset with legend; the hint is each radio's
description; the name reading is part of the label ("USA, SNES, Names read as N!a").
Cards keep their focus when chosen (the radios are rebuilt only when the set of choices
changes). Disabled while converting. The quiet DS line is a polite live region (it appears
when a slot is chosen); an automatic SNES choice is announced with the file ("kana-opening.srm:
SNES save, read as the Japanese Super Famicom version (only it reads every name). 1 of 3
slots can be used.").

## Engine integration

- `?mock=1` loads `mock-engine.js` and uses `window.MockSaveEngine`; a "Preview mode"
  banner says the data is fake and offers sample files.
- Otherwise `app.js` uses `window.SaveEngine` if a script already defined it, else loads
  `engine.js` next to the page. If that fails, the engine error state is shown. **The mock
  is never a silent fallback**: a fake engine must not hand a player a fake save. (The
  contract also mentions using the mock "when the real engine is absent"; this follows the
  stricter brief.)
- `load(onProgress)` starts immediately on page load; files can be chosen meanwhile.
- `inspect` runs per file once the engine is ready, with `snesVersion` set to the file's
  chosen version and `role` set to the box it is in (the role only labels the signals; the
  page knows which panel a reading belongs to, so readings kept across a swap stay valid); an SNES file is then read in the other version too (see Game version). A
  file replaced or swapped during inspection is tracked by identity so a late answer can't
  land in the wrong panel; an engine that ignores `snesVersion` gives identical readings, and
  the name lines simply stay hidden.
- `convert` receives exactly the contract's request, with `version` on each file that shows
  a version choice. Thrown exceptions become a refusal with the error as technical detail.
- **Error detail.** Technical detail for a thrown error (engine start or `convert`) always
  begins with the error's name and message, followed by its stack when the stack adds frames.
  Chromium's stack already starts with the message; Firefox's and Safari's are frames only, so
  the message is put in front (QA round, October 25).
- **Contract v1 and v2.** The page works with both. v2-only fields are used when present
  and degrade when absent: `keepStorySource` → fall back to `campaignSource` (and with
  neither, the slot is offered and `convert` decides); `sidecarHolds` → generic callout
  sentence; warnings as strings or `{text, detail}`; missing `losses`, `warnings`,
  `newGamePlus` or `sidecarUsed` are treated as empty; without `versionCheck` the name nudge
  falls back to unreadable party bytes. Party names are NFKC-normalized for
  display in the page as well, so a v1 engine's full-width DS names ("Ｍａｒｌｅ") show as
  "Marle".
- Downloads are `Blob` object URLs with the engine's file names, revoked when the result
  is cleared.

### Mock scenarios

The mock answers in the v2 shape. Platform comes from the extension. Words in the file
name select the scenario: `finished` (finished game, New Game+, save count above 99 kept
in a restoration file on the way to DS), `refuse` (convert refusal), `early` (DS → SNES
with nothing lost but a restoration file that keeps DS map progress), `empty` (all slots
empty), `unreadable` (inspect fails); a restoration file whose name contains `other` makes
convert refuse, as the real engine does. Versions: `sfc` in an SNES name is a Japanese Super
Famicom save (kana read as Japan, unreadable bytes read as USA, with a signal suggesting
Japan); converting it as USA refuses in either box with the engine's message and top-level
signal, as the real engine does (samples "Super Famicom to Japanese DS", "DS to Super
Famicom"). `mangled` in an SNES name is a save no SNES version reads (no suggestion; sample
"SNES names unreadable"). `jp` in a DS name is a Japanese DS save with kana names. Read as USA,
the `sfc` party looks like plausible Latin ("N!a", like the real save) and `versionCheck`
carries the problem. `garbled` in a DS name fails slot 1's `versionCheck`; as the save to
continue from it converts with a DS version warning (sample "DS names unreadable"). Signals
take the inspect `role`; convert returns `versionSignals`. With `mockv1=1` the `sfc` refusal
has the old generic message and no signal fields. `transferred` uses the real
keys and order (`ds_history` on a return trip to DS). Names that the destination version can't show become eight identical name
losses plus "Original names before text conversion" in the restoration file, as in the real
engine. Samples "Super Famicom to Japanese DS" and "Japanese DS to SNES" load them.
Round 8: inspect carries `readableVersions`/`suggestedVersion` (an `sfc` save reads only as
Japan, so the page picks Japan), `dsLanguage`/`dsVersionRequiredForKana` (`jp` DS slots are
Japanese, other DS slots English) and `completionProven`; convert carries `keptNames`,
`keptDestinationStory`, `restorationNote`, `newGamePlusNotCarried`, the `options` key, one
loss per item in the engine's "Name (0xID): reason" form, grouped DS records, keep-story
party and technique losses, and a technique warning naming Frog on DS → SNES. New words:
`late` (finished DS game, title unlock offered on the way to SNES), `sanctum` (convert refuses
with the DS-only-area instruction), `badbag` (one admission problem per bag entry; usable with
"Keep the destination's story"). Kana into an English DS slot without a version refuses with
the engine's generic message, as the real engine does. Samples "Super Famicom to USA DS",
"Finished DS game to SNES", "Saved in a DS-only area", "Damaged bag". Two mock answers are
what the engine is meant to send rather than what it sends today (see Open points): the
DS-only-area refusal's `error` and the technique warning. `mockdelay=<ms>` sets the fake load time,
`mockfail=1` makes loading fail, `mockv1=1` answers in the v1 shape (no `keepStorySource`,
`versionCheck` or `sidecarHolds`, warnings as strings, DS names full-width) to check the fallbacks. In
the mock, slot 2 of an SNES sample (saved in the field) becomes usable with "Keep the
destination's story"; that only demonstrates the UI, not the real converter's rule.

## Help page and outside links

The repository is private, so the site carries what players need itself. `help.html`
shares the stylesheet and covers, in this order: before you convert (including leaving the
DS-only areas before saving); replacing the save file in an emulator; what to check in the
game; what moves and what stays (`#moves`: settings travel, the button layout and other
version-only settings stay, the destination's DS-only content stays unless a restoration file
brings yours back, and DS content opens as the story reaches it for a save from SNES: the
Lost Sanctum gate after the Black Omen, the late Extras movies); the restoration file (now
listing the clear count, Arena monster and training, Lost Sanctum / Vortex progress and the
SNES bag order); return trips; the
other options (keep the destination's story, New Game+); choosing the game version
(`#game-version`, linked from the SNES version hint); supported versions; known limits;
privacy; license (with the MIT text under a disclosure). Facts come from
README.md, the operator guide and the release notes, restated for players; nothing
on it names CLI flags or profiles. Supported versions says Steam (PC) saves are converted
only by the command-line version, because it needs the player's own Steam game program;
the page offers no Steam support. The converter page links to it from the footer, the
restoration-file option ("More about return trips") and the result checklist.

`assets/site-links.js` holds the only outside URLs (`project`, `manual`, `releaseNotes`),
all `null` today. Any element with `data-site-link="<key>"` starts hidden and is shown with
that URL when the key is set, so publishing the repository later is a one-file change.

`assets/site-version.js` fills the footer version on both pages from `manifest.json`: the
version in the wheel's name (`saveconv-<version>-py3-none-any.whl`), which
`scripts/build_web.py` builds from `pyproject.toml`. It is the same wheel the engine verifies
and installs, so a release needs no design-file edit. The label (`data-site-version`, its
separator inside, number in `data-site-version-number`) starts hidden and appears once the
manifest is read, before the engine is ready and even if the engine fails; without a build
(`web/` served as is) it stays hidden. The page no longer reads `SaveEngine.version`; the
mock's `version` is `"mock"`, not a release number.

The emulator steps (find the file named after the game, back it up, rename the new one to
match, load from the game's menu, never load an older save state) are ordinary emulator
practice, not something the project's evidence tested; they stay generic on purpose
because emulators differ.

## Layout

- Max width 68rem. Masthead: text left, gate art right. Step headings sit on a dotted
  vertical timeline with numbered brass rings.
- Desktop (> 52rem): panels side by side with a 6.5rem direction column between them.
- Tablet/phone (≤ 52rem): panels stack; the direction arrow turns downward and sits in a
  row with the swap link. ≤ 40rem: the timeline rail is dropped, markers sit above
  headings, the gate art shrinks above the title, the Convert button is full width.

## Visual system

- **Type:** system UI sans for everything functional; a system old-style serif stack
  (Iowan Old Style, Palatino, Georgia) for display headings and slot numbers. No web fonts.
- **Colour:** light = parchment (#f5f0e6) and ink indigo (#2f2a7a) with brass (#8f5d00);
  dark = deep night (#0e1020) with amber (#f2b84b) and periwinkle lines. SNES badge violet,
  DS badge teal; both always carry text, never colour alone. Tokens live in `:root` and
  the dark-scheme block; components use only tokens.
- **Art:** one inline SVG "gate": tick ring, dashed rotating ring (90 s per turn, stopped
  under reduced motion), a tilted dotted orbit with two diamond "eras", clock hands. Drawn
  for this page; no game sprites, logos, screenshots, fonts or music.
- **Party marks:** a circle with the member's initial, coloured from a small palette by
  name. Custom names work; nothing pretends to be a character portrait. Names are
  normalized (NFKC) and wrap inside the card, so long or full-width names can't stretch
  or letter-space the layout.

## Accessibility (WCAG 2.2 AA)

- Landmarks: skip link to the steps, `header`, `main`, `footer`, preview `aside`.
  Headings h1 → h2 per step → h3 per panel/result block.
- File pickers are real `<input type="file">` elements, visually hidden but focusable;
  the drop zone (or the "Change" link once a file is chosen) shows the focus ring. Their
  accessible names change to "Change the save to continue from (now chrono.srm)".
- Slot cards are native radios inside a `fieldset`/`legend`; arrow keys move between
  usable slots. Unusable slots are disabled radios whose label includes the reason, and
  the group's note summarises how many can be used. Cards are rebuilt only when a file's
  contents change, so keyboard focus survives selection.
- Convert uses `aria-disabled` rather than `disabled` so it stays reachable and its
  `aria-describedby` plan explains what is missing.
- Live regions: engine stage changes (`role=status`, at most three messages); a polite
  announcer for "chrono.srm: SNES save. 1 of 3 slots can be used.", swaps and "Converting…";
  panel and pair errors use `role=alert`. After converting, focus moves to the result heading,
  which speaks the outcome, and the announcer is emptied (with any message still pending) so it
  neither repeats the outcome nor keeps saying "Converting…"; the
  refusal's version button moves focus to the radio it chose. The name notes are polite live
  regions that only speak when their text changes.
- Contrast and target size: axe-core (WCAG 2.0/2.1/2.2 A and AA plus best practice) reports
  no violations in 46 states (round 8: DS kana question, New Game+ offer, grouped losses with
  their lists open, DS-only-area refusal, damaged bag) at desktop and mobile width, light and
  dark. Keyboard-only runs choose both versions with arrow keys and convert, answer the DS
  question, tick the New Game+ offer and open a "Show N more" list.
  Links and small buttons have 24px minimum targets. Focus rings are 3px with offset in both
  schemes.
- Contrast holds during state changes too: buttons fade only their border. Fading the Convert
  label and background together between enabled and disabled passed through about 1.0–1.6:1
  at the midpoint (frame sampling, all three engines, both schemes), so colors switch at once.
  Other transitions keep their text color and move between backgrounds that both pass.
- `prefers-reduced-motion` stops all animation; `forced-colors` keeps the selected slot,
  the selected version and the unavailable button distinguishable.

## Copy deck

Voice: second person, plain words, short sentences, no jargon on the main path ("restoration
file", not "sidecar"; "the save to continue on", not "template").

| Place | Copy |
|---|---|
| Eyebrow | SNES ⇄ Nintendo DS |
| Title | Chrono Trigger Save Transport |
| Lede | Carry your playthrough to the other version of the game and keep playing where you left off. |
| Assurances | Your saves never leave this computer. Nothing is uploaded. · Your files are never changed. You download a new copy. · Keep a backup of your saves anyway. |
| Step 1 | Choose your saves — Save in the game on the world map or at a save point, close the emulator, then pick the two files. SNES and Super Famicom saves end in .srm; DS saves end in .sav or .dsv. |
| SNES version | Which version is this save from? — hint by evidence: "Only the Japanese Super Famicom version reads every name in this save, so it is chosen. If the save is from the USA SNES version, choose USA." / "Both versions read the names in this save. Choose the one that shows the names you gave." / (unknown) "An SNES save doesn't record it, and it decides how names are read." + More about versions. — USA · SNES / Japan · Super Famicom (each with "Names read as …" when the readings differ) |
| DS version | Asked only for kana: Which DS version is this save from? — Your names are in kana, which only the Japanese DS version can show. This decides whether they move. — Japan · Your kana names move in / USA or Europe · It keeps its own names; the restoration file keeps yours. Otherwise a quiet line: "Japanese DS version: slot 1 is set to Japanese, which only that version has." or "Any DS version: USA, European and Japanese DS saves take these names the same way." |
| Source panel | Continue from — The save you have been playing, from either version. Legend: Which slot do you want to continue? |
| Destination panel | Continue on — A save from the other version. The slot your playthrough goes into must hold a normal in-game save; an empty slot can't be used. Legend: Which slot should the playthrough go into? (The slot note says it is replaced in the new copy.) |
| Step 2 | Convert; More options — Most players don't need these |
| Keep story | Keep the destination's story — Moves your characters, their levels, techniques and equipment, your items and gold, but keeps the destination slot's own chapter, place and party members. Normally the whole playthrough moves. |
| New Game+ offer | Also unlock “New Game +” on the title screen — Slot 1 of X has finished the game, but Y doesn't offer “New Game +” on its title screen yet. Tick this to add it to the new copy's title screen. The title screen belongs to the whole file, not to slot 1, and the other slots' saves stay as they are. Your playthrough's own New Game+ progress moves either way. |
| New Game+ | Unlock "New Game +" on the title screen — Your playthrough's own New Game+ progress always moves. This also adds the "New Game +" choice to the destination file's title screen, which normally appears only after finishing the game on that file. It only takes effect when the slot you continue from has finished the game. |
| Restoration | Restoration file, for a return trip — Bringing a playthrough back to the version it came from? Add the restoration file that was saved alongside that earlier conversion (its name ends in .saveconv.sidecar.json). It puts back what the other version couldn't hold, such as DS-only items. |
| Engine error | The converter couldn't start. Check your internet connection and reload the page. (The first visit downloads the converter itself; your saves are never sent anywhere.) |
| Footer | Help and known limits: the restoration file, return trips, replacing the save file in an emulator, what to check in the game, choosing the game version, and what is supported. · Validated with Chrono Trigger (USA) on SNES, Chrono Trigger (Japan) on Super Famicom, and Chrono Trigger (USA) (En,Fr), (Europe) (En,Fr) and (Japan) (En,Ja) on DS. Other versions are untested. Emulator save states are not supported, only in-game saves. · (when configured) Source code and the full manual for the command-line version. · A fan-made tool, not affiliated with or endorsed by Square Enix. Chrono Trigger is a trademark of its owner. No game content is included. MIT license · Version [from the build manifest, e.g. 1.1.0] |
| Vacant slot | Empty. / No usable save in this slot (never saved, or unreadable). (+ destination: To use it, make a normal in-game save here first.) |
| Restoration card | Also download the restoration file — It keeps what the SNES version has no place for: [sidecarHolds, six then "Show N more"] / It keeps details the SNES version has no place for. — Keep it in the same folder as the converted save. If you bring this playthrough back to DS, add it under "More options" and those details are put back. |
| What stayed | What stayed from [file] — Its story: chapter, place and party members · Its own names in place of yours (the restoration file keeps yours) · Its DS-only content: Arena of the Ages, Lost Sanctum and Extras · Its button layout and the settings only the DS version has |
| No restoration file | No restoration file was used. — If this playthrough was on the DS version before, add the restoration file from that earlier conversion under “More options” and convert again. |

State-specific strings are in the States table above and in `app.js` next to the code
that shows them. Engine messages (`error`, admission `problems`, `losses`, `warnings`,
`reason`) are shown verbatim; the page adds framing only (a version refusal is prefixed with
the file it is about). Two exceptions keep one voice: the name nudge is written by the page
from `versionCheck` (so it can name slots and the page's choices), and a version name warning
is replaced by the page's sentence naming the file. Both are chosen from the engine's
structured fields, never its wording. The technical detail always stays available.

## Decisions and rejected alternatives

- **Single page, not a wizard.** Players need to see both files' slots together to choose
  well, and a refusal often sends them back to step 1. A wizard would hide that context.
- **Direction inferred, not chosen.** A direction toggle invites contradictions with the
  files. Inference plus a same-version error and a Swap link covers mistakes.
- **The only usable slot is chosen, in either box (round 8).** Earlier rounds left the
  destination slot to the player even when only one could be used, because that slot is
  replaced. The audit asked for fewer decisions with no alternative: with one usable slot
  there is nothing to choose, the output is a new file, and the note says which slot is
  replaced and that the player's file stays as it is.
- **DS version asked only for kana (round 8).** The three-way DS question (round 3) had no
  consequence for almost every player: USA and Europe convert alike, and a Japanese DS
  differs only for kana names. It is now a question only when kana names are coming into a
  slot not set to Japanese, and a quiet stated assumption otherwise. The report no longer
  records "Europe" for European players; nothing in the conversion depended on it.
- **SNES version chosen from the engine's evidence (round 8).** Round 3 rejected guessing
  because both versions read the same bytes as plausible names. `readableVersions` is not a
  guess: it lists the versions that read all seven names and the Epoch without unknown bytes.
  When only one does, choosing the other would refuse or garble names, so the page chooses it,
  says so, and leaves the choice overridable. When both do, USA stays and the player compares
  the readings as before.
- **Item names read from the loss detail.** The web summary sends one loss per item with the
  name inside `detail`; the page reads that one fixed form (as the CLI does) to list names
  compactly, and shows anything else as sent. A structured item list from the engine would
  remove this (Open points).
- **Keep the New Game+ option enabled with a note**, rather than disabling it, because the
  converter's own rule decides and reports the outcome; disabling would hide that rule.
- **Mock only with `?mock=1`.** Rejected the contract's silent fallback (see above).
- **No dry-run step.** The CLI previews before writing to protect files on disk; here the
  output is always a new download, so convert-then-review gives the same safety in one step.
- **No theme toggle.** Following the system scheme is enough and avoids storing state.
- **No external fonts or icon sets.** System stacks look native everywhere and keep the
  page private and fast; the few icons are CSS shapes.
- **Rejected pixel-art styling.** It would read as imitating the game's sprites.
- **Version on the file, not a page-wide region switch.** Players can mix versions (a
  Japanese Super Famicom save into a USA DS), and the SNES choice changes how that one file
  reads. A page-wide "region" would be wrong for half the pairs.
- **Name readings instead of guessing the version.** Both versions read the same bytes as
  valid but different names ("N!a" and "いロノ"), so no reliable automatic detection exists;
  showing both readings lets the player decide from names they know. Auto-switching on the
  `<0x..>` signal was rejected: it would silently change a choice the player can see.
- **DS version shown only for the save to continue on, and only when it matters.** Nothing
  reads differently for a DS source; showing a choice that does nothing would teach players to
  ignore it (round 8 applies the same rule to the destination).

## Open points for the engine and lead

- Resolved in round 4 (engine round 3): `slots[].versionCheck` drives the name nudge, the
  wrong-version refusal has its own plain message, and every `summary.transferred` key is
  documented and labelled.
- Resolved in round 5 (engine round 4): version refusals and warnings carry structured
  signal fields, and inspection takes a `role`; the page no longer reads any engine wording.
  The engine's refusal says "this save" for either file, so the page names the file before it.
- A version refusal's top-level signal is the first name clue (source first). If a DS source
  had an unreadable-name clue that did not itself stop the conversion and the SNES destination
  did, the message and fields would describe the DS file, and the page would offer no button.
  Not seen in practice; mentioned for the engine owner.
- Resolved in round 8 (M44): `readableVersions`, `dsLanguage`, `dsVersionRequiredForKana`,
  `completionProven`, `keptNames`, `keptDestinationStory`, `restorationNote`,
  `newGamePlusNotCarried`; names kept from the destination are no longer "adjusted", nor
  listed as moved; keep-story's party loss reads "The destination's party was kept with its
  story."; the restoration list says "SNES bag order".
- Open after round 8 (engine; reproductions in the design8 report):
  1. A save inside a DS-only area refuses with `error` "Save on the world map or at an in-game
     save point before converting." The DS-only-area instruction is only in `detail`:
     `_refusal` matches "save point" in it first. Inspect also admits that slot
     (`campaignSource.ok` true), so its card looks usable.
  2. A damaged bag refuses with the generic `error`; inspect's `problems` are one per entry,
     each with a technical parenthetical.
  3. The unusual-technique warning ("Frog's technique data is unusual in this save; it is
     carried as it is") is a report issue, not a report warning, so `summary.warnings` never
     carries it; `_plain_warning` also has no mapping for it.
  4. A wrong restoration file's `error` contains the temporary path and "choose --sidecar-in
     PATH"; it also has no `kind`, so the page can't offer "Remove the restoration file".
  5. `summary.losses` has no field or kind: keep-story's deliberate technique and key-item
     preservations read "A value was adjusted…" / "Some inventory values were adjusted…" and
     sit under "What couldn't move"; item names have to be read from `detail` text.
  6. `newGamePlusNotCarried` is a CLI sentence ("Add --unlock-new-game-plus …"); the page uses
     it only as a flag.

- `engine.js` is loaded by `app.js`, not by a `<script>` tag, so the engine file only needs
  to define `window.SaveEngine` and start work in `load()`.
- `location` values other than `"world"` and `"save point"` (including `null`) are shown
  as "Elsewhere".
- Warnings: the page shows the engine's plain `text`; the mapping from converter warnings
  to plain text (and dropping the campaign scope statement) is the engine's job (contract
  v2).
- New Game+: the option stays as designed; the result reports the engine's
  `newGamePlus.reason` until the unlock is wired.
- The help page's emulator steps and the "never load an older save state" warning are
  general practice; review them if the lead wants emulator-specific instructions.

Resolved with the lead (October 25): mock only with `?mock=1`; footer links configurable
in one place with the essentials on `help.html`; `.dsv` accepted in either box (the engine
unwraps a `.dsv` source); keep-destination-story uses `keepStorySource`; the
replace-the-file checklist step stays.

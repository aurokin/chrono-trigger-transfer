# Browser engine API

This is the contract for rebuilding the page. It requires no Python knowledge.
The browser engine supports **SNES ↔ DS only**, including Japanese Super Famicom,
USA/Japan/Europe DS, raw DS saves and DeSmuME `.dsv`. Steam remains a CLI workflow.
The page under `web/` (M49) is built on this interface; its design notes are in `web/DESIGN.md`.

## Include and initialize

```html
<script src="engine.js"></script>
<script>
async function initialize() {
  try {
    const {version} = await SaveEngine.load(({stage, fraction}) => {
      // stage: runtime | package | ready; fraction: 0 | 1, per stage
      document.querySelector('output').textContent = `${stage}: ${fraction}`;
    });
    console.log(version);
  } catch (error) {
    // Show error.message and a Retry action calling initialize() again.
  }
}
</script>
<output></output>
```

`window.SaveEngine` is frozen. Its methods return Promises. `version: string`
is a getter, authoritative after loading; before loading it is a fallback value.
`load(onProgress?: (progress: {stage: string, fraction: number}) => void)` resolves
`{version: string}`. A callback immediately receives the latest state; duplicate
updates are possible. Progress is staged, not a download percentage. Keep callbacks
short and nonthrowing. Concurrent loads share initialization. `inspect` and `convert`
automatically load the engine, so calling `load` first is optional.

Loading failures reject with an `Error`: network/CDN unavailable, manifest or wheel
unavailable/invalid, checksum mismatch, package version mismatch, Python startup
failure, or worker failure. A subsequent call retries initialization; a crashed
worker rejects all pending requests and the next call creates another worker.
The page should distinguish this exception from an ordinary conversion refusal.
Module Web Workers, WebAssembly and Web Crypto are required. Use HTTPS or localhost.

The worker fetches the pinned Pyodide `v314.0.7/full/` distribution from
`https://cdn.jsdelivr.net/pyodide/`. The entry `pyodide.js` has a checked-in SHA-384
integrity value. Its verified bytes execute via a temporary Blob module URL.
Supporting assets are `pyodide-lock.json`, `python_stdlib.zip`, `pyodide.asm.wasm`,
`pyodide.asm.mjs`, and the runtime's micropip wheel. Supporting files rely on the
pinned CDN distribution, rather than the entry script's SRI digest.

Next it fetches `manifest.json` beside **engine.js**, then the named wheel beside
that manifest. The build manifest is `{version: string, wheel: string, sha256: string}`.
The wheel filename must match `saveconv-[\w.]+-py3-none-any.whl`; the digest is 64
lowercase hex digits. The worker checks SHA-256, installs the verified bytes with
`deps=False` (no PyPI dependency resolution), and checks the installed version against
the manifest. The manifest detects inconsistent assets; it is not an independent
signature against a compromised site. The same Python wheel powers the CLI.

No save bytes leave the computer. Runtime and site requests are GETs, never uploads;
CDN requests reveal ordinary connection metadata. Files enter the worker as cloned
buffers; originals stay owned by the page. Python uses an isolated in-memory
filesystem directory for each call and deletes that directory afterward. There is
no server conversion, analytics, persistence or service worker in the engine.
A page must preserve this property: do not send files, summaries or restoration
files to telemetry, error-reporting services or a backend. The engine cannot erase
copies held by the page; release references when a player clears a file.

On the measured macOS arm64 host, three fresh Chromium contexts loaded in
1,891 / 1,789 / 1,758 ms (median 1,789 ms). Unique decoded HTTP asset bodies
totalled 14,040,637 bytes, including a 383,026-byte wheel; compression changes
actual wire transfer size. These local timings are not a slow-device guarantee.

After initialization, inspection/conversion need no network. First load needs the
site and CDN; ordinary caching does not promise durable offline availability.
Self-hosting the pinned runtime would require changing `runtimeURL` and maintaining
its integrity pin. That is not the current build.

## Inspect one file

```js
const bytes = new Uint8Array(await file.arrayBuffer());
const info = await SaveEngine.inspect(bytes, file.name, {
  role: 'source',       // 'source' (default) | 'destination'
  snesVersion: 'japan'  // omit to let each slot's names decide; 'usa' | 'japan' forces one
});
```

`bytes` is a `Uint8Array` containing the complete battery save, not an emulator
state. `filename` is a string used for wrapper validation and display. A Windows
file-picker basename is sufficient. `options` may be omitted. `role` only labels
version signals; it does not change slot parsing. DS names are read using the
slot's own encoding; there is no `dsVersion` inspection option.

This resolves either `{ok: false, error: string}` or the success fields below.
An invalid SNES version additionally returns the version signal fields and
`versionSignals: VersionSignal[]`. Unsupported bytes resolve a failure, rather
than rejecting. Runtime/programming failures may reject. Inspection never changes
bytes and cannot guarantee that a later pair will convert: conversion admission
also depends on the other file, options and restoration file.

| Field | Type | Meaning |
|---|---|---|
| `ok` | `true` | File framing was recognized; individual slots can still be invalid. |
| `platform` | `'snes' \| 'ds'` | Detected from contents. |
| `wrapper` | `'raw' \| 'dsv'` | DeSmuME footer framing, independent of slot language. |
| `titleNewGamePlusUnlocked` | boolean | File-level title-screen gate, independent of a slot's cycle. Always false when no slot holds a readable saved game: no checksum covers the gate byte. |
| `slots` | Slot[3] | Always slots 1, 2, 3, in that order. |

Each `Slot` has these fields (all present unless explicitly stated):

| Field | Type | Meaning / presentation |
|---|---|---|
| `index` | `1 \| 2 \| 3` | One-based choice passed to conversion. |
| `state` | `'saved' \| 'empty' \| 'invalid'` | Only saved slots are selectable. |
| `party` | string[] | Active party names, normalized for display; not a full roster. |
| `leaderLevel` | number \| null | First active member's level. |
| `playtime` | string \| null | `HH:MM`; null when unknown. |
| `saveCount`, `gold` | number \| null | Inspected resources. |
| `counter` | string \| null | Hex story counter, useful in details. |
| `chapter` | null | Reserved; the engine supplies no chapter title. |
| `location` | `'world' \| 'save point' \| null` | Save category, not a geographical location name. Null includes off-save-point saves. |
| `newGamePlus` | boolean | This slot is in a New Game+ cycle. |
| `finishedGame` | boolean | Cycle/DS clear-count clue; use `completionProven` for unlock eligibility. |
| `completionProven` | boolean | Shared unlock planner recognizes completion evidence. False for unchecked slots. |
| `destination` | Check | Structural destination eligibility. |
| `campaignSource` | Check | Admission for carrying source story/location. |
| `keepStorySource` | Check | Admission without carrying source story/location. |
| `versionCheck` | VersionCheck | All seven character names plus Epoch are checked, even names outside the active party. |

`Check` is `{ok: boolean, problems: string[]}`. It may additionally contain
`kind: 'damaged_bag' | 'ds_only_area'`, `count: number` for a damaged bag,
and `detail: string` with a player explanation. A false check explains why that
role/mode is unavailable; an empty or invalid slot has false checks in all modes.
For a saved slot, `destination.ok` is structural only: an unreadable SNES destination
name block can still refuse conversion. A saved keep-story source has `ok: true`;
pair-dependent names, techniques and other constraints are checked by `convert`.
A failed `campaignSource` check on a saved slot also has `nextStep: string`, the sentence a
refusal for that cause carries; empty and unreadable slots have only `problems`.
Use a preview as the final eligibility check, and display its shared refusal: a preview
refuses with exactly the payload the conversion would return.
Do not assume every `problems`/`detail` string is polished player wording.

`VersionCheck` has `{ok: boolean|null, problems: string[], detail: string|null,
signals: VersionSignal[]}`. Saved slots also have:

| Field | Type | Meaning |
|---|---|---|
| `readableVersions` | Array<'usa' \| 'japan'> | SNES codecs reading all eight names; empty for DS. |
| `suggestedVersion` | `'usa' \| 'japan' \| null` | Unique readable codec, or an alternate fitting an unreadable selection. Not region proof. |
| `namesContainKana` | boolean | Kana in names decoded using the selected SNES codec. False for DS. |
| `usedVersion` | `'usa' \| 'japan' \| null` | SNES codec this slot was read with; null for DS. |
| `detected` | boolean | True when no `snesVersion` was given and the names fit only `usedVersion`. |
| `dsLanguage` | `'japanese' \| 'english' \| 'french' \| null` | DS slot language 0/1/3; unknown values return null. |

Empty/invalid slots have `versionCheck.ok: null`, empty problems/signals and null
detail; the extra saved-slot version fields are absent. Their party is empty,
resource/story/location fields are null, and cycle/completion flags are false.

A `VersionSignal` is `{kind: 'version', role: 'source'|'destination', platform:
'snes'|'ds', chosenVersion: string|null, suggestedVersion: 'usa'|'japan'|null,
slot: number|null, reason: 'name_encoding'|'assumed_version'|'detected_version'|'invalid_choice'}`.
`assumed_version` means no version was chosen and the names fit both, so USA is used;
`detected_version` means no version was chosen and the names fit only `chosenVersion`,
which is used. A detected version comes with a warning sentence saying so, and no question.
It describes the supplied/preflight reading; on successful conversion the selected
versions in `source` and `destination` describe what was actually used.

## Convert or preview a pair

```js
const options = {
  sourceFilename: sourceFile.name,
  destinationFilename: destinationFile.name,
  sourceSlot: 1,
  destinationSlot: 2,
  snesVersion: 'usa',
  preview: true
};
const plan = await SaveEngine.convert(sourceBytes, destinationBytes, options);
if (plan.status === 'refused') {
  // Display plan.refusal.message and plan.refusal.nextStep.
} else {
  // Display plan.text, or present its moved/kept/losses/notes/warnings fields.
}
// After the player accepts the preview:
const result = await SaveEngine.convert(sourceBytes, destinationBytes,
  {...options, preview: false});
```

Both byte arguments are `Uint8Array`; options is an optional object:

| Option | Type / default | Meaning |
|---|---|---|
| `sourceFilename` | string / `source.sav` | Actual picker filename recommended; no filesystem authority. |
| `destinationFilename` | string / `destination.sav` | Determines suggested output name and `.dsv` validation. |
| `sourceSlot`, `destinationSlot` | number / 1 | Integers 1–3. Always show the selected slot; there is no browser auto-selection. |
| `snesVersion` | `'usa' \| 'japan'` / omitted | Applies to whichever file is SNES. A unique readable codec is selected automatically if omitted; otherwise USA is assumed with a note. |
| `dsVersion` | `'usa' \| 'europe' \| 'japan'` / omitted | Forward destination text choice; Europe aliases USA. Ignored for DS → SNES. Does not override the source DS slot language. |
| `keepDestinationStory` | boolean / false | Keep destination story/location/key items/available party. Replace ordinary item counts exactly, including consumed items. |
| `unlockNewGamePlus` | boolean / false | Opt-in title-screen unlock, only if source completion is proven. |
| `restorationFile` | `{bytes: Uint8Array, filename: string}` / omitted or null | Explicit file from an earlier conversion; unreadable or mismatched files refuse. |
| `preview` | boolean / false | Return the same shared preview as the CLI, without save/restoration downloads. |

Use the documented types. Unknown options are ignored; there is no strict mode,
overwrite control, output-format override or Steam executable option in this API.
Only one destination slot is replaced in a new copy. The destination's wrapper is
preserved, and input arrays are never detached or modified.

### Version questions and New Game+

Inspect both files after upload and again after a SNES version change. If only one
SNES codec reads every name, suggest it; if both do, ask which game the player uses,
with USA as the announced fallback. Overlapping characters cannot establish the
cartridge version. If neither fits, ask for a supported in-game save and retain
the inspection diagnostics for details. Use `versionCheck.problems` for the name
explanation; do not infer success just from Latin-looking active party names.

When a Japanese SNES source has kana and a non-Japanese DS destination, ask whether
the destination game is Japanese or USA/Europe. `dsVersion: 'japan'` carries kana;
`'usa'`/`'europe'` keeps destination names where kana cannot be represented. Omitting
this choice refuses. A Japanese source with explicitly wrong `snesVersion: 'usa'`
refuses. The reverse direction also guards unreadable SNES destination names.

Offer the New Game+ checkbox when the selected source's `completionProven` is true
and the destination file's `titleNewGamePlusUnlocked` is false. A title gate alone
is not source completion proof. Conversion returns authoritative `newGamePlus`:
`completionProven: boolean|null`, `titleUnlocked: boolean|null`, `carried: boolean`,
`text: string|null`, `actions: Action[]` on successful/preview results. `carried` means this request applied the unlock; an already
unlocked destination can have `titleUnlocked: true, carried: false`. A request
without completion proof converts without unlocking and explains the skipped unlock.

### Conversion result, every public field

The result is the shared CLI report envelope plus three downloadable artifacts
and `versionSignals`. The former `summary`, `sidecar`, `ok`, `error`, `detail` and
`report` page fields are removed. Branch on **status**, never on an old `ok` field.

| Field | Type / presence | Meaning |
|---|---|---|
| `tool` | `{name: string, version: string}`, always | Tool identification. |
| `status` | `'converted' \| 'preview' \| 'refused'`, always | Ordinary failures resolve a refusal. |
| `direction` | `'snes-to-ds' \| 'ds-to-snes' \| null` | Null before a plan exists. |
| `source`, `destination` | FileIdentity \| null | `{file: string|null, platform: string, version: string|null, slot: number|null}`. Version is not a detected region guarantee. |
| `output` | `{file: string|null, format: 'raw'|'dsv', loadSlot: number|null, loadInstruction: string}` \| null | Suggested name, explicit in-game load slot, and the sentence telling the player what to do with the new save (the last line of `text` after a conversion). SNES uses `raw`. |
| `moved` | Entry[], always | Groups with explicit writes; does not promise every value moved. |
| `kept` | Entry[], always | State retained from the destination. |
| `losses` | Loss[], always | Values unavailable/adjusted in this version; inspect `restorable`. |
| `warnings`, `notes` | `{kind: string, text: string, actions?: Action[]}[]`, always | Display supplied sentences. A warning also has `subject: 'source' \| 'destination' \| null`: the file it is about, or null when it concerns the conversion as a whole. |
| `restorationFile` | RestorationState, always | Described below. |
| `newGamePlus` | object, always | Described above; unknown facts are null on early refusal. |
| `refusal` | `{kind: string, message: string, nextStep: string, actions: Action[]}` \| null | Non-null on refusal. Use the kind for recovery and supplied text for display. |
| `text` | string, success/preview only | Complete shared player summary; matches CLI sentences including filenames, before CLI-only action hints. Render as plain text with line breaks. |
| `actions` | Action[], success/preview | Top-level actions; preview offers `run_without_preview`. |
| `versionSignals` | VersionSignal[], always | Selected-file preflight clues, in source then destination order. May coexist with a non-version refusal. |
| `outputArtifact` | Artifact \| null, always | New save bytes on conversion only. |
| `restorationArtifact` | Artifact \| null, always | Return-trip file bytes on conversion when written. |
| `reportArtifact` | Artifact \| null, always | UTF-8 shared report JSON; preview can supply a report, early refusals do not. |

`Entry` is `{kind: string, what: string, items?: Item[]}`.
`Loss` adds required `restorable: boolean`. `Item` is `{name: string, id: number,
count: number}`; quantities aggregate by item ID, equipment losses count pieces.
Technical retained-setting reasons stay in the downloadable report. Do not deduplicate solely by kind: the same kind may describe
several distinct items/history sections. Arrays can be empty.

`Artifact` is `{filename: string, bytes: Uint8Array}`. The filename is a basename,
not a path. Suggested save name is `<destination-stem>-continued<extension>`;
restoration name is `<output-name>.restoration.json`; report name is
`<output-name>.report.json`. No artifact is a URL. To offer a download:

```js
function download(artifact, type = 'application/octet-stream') {
  if (!artifact) return;
  const url = URL.createObjectURL(new Blob([artifact.bytes], {type}));
  const link = document.createElement('a');
  link.href = url; link.download = artifact.filename; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
download(result.outputArtifact);
// Offer a separate button for the restoration artifact; browser policies can
// block multiple automatic downloads from one interaction.
```

A refusal returns no downloads. A preview can return an output metadata object
but its save/restoration artifacts are null. A pair-dependent preview refusal
can retain plan metadata/arrays; early refusals have null identities/output and
empty arrays. Render `refusal` first whenever status is refused.

### Restoration flow in both directions

`RestorationState` is `{written: boolean, used: {file: string, restoredCount: number}
|null, candidates: string[], note: string|null, actions?: Action[]}`. `written` describes this call's
new restoration artifact. `used` describes the earlier uploaded restoration file;
these are distinct. `restoredCount` counts restored values, not bag quantities.
After a New Game+ started since the earlier conversion, `note` also says how many
values the new cycle left out.
The browser cannot discover neighboring disk files, so `candidates` is normally
empty. Display `note` once, without also paraphrasing the same paragraph in `text`.

Every first trip can produce a restoration file. DS → SNES stores DS-only items,
gear and histories that SNES cannot hold. SNES → DS can retain SNES-specific bag
order and original names/values needed on return. Save **both downloads**. To
return, select the converted/played save as source, an original-platform save as
destination template, and upload the restoration file created by that earlier
trip. Pass it in `restorationFile`. Convert and retain the newly produced pair for
the next trip. A mismatched direction, slot, progress or unreadable file refuses;
show `refusal.message` and ask for the matching file, or let the player deliberately
remove it and review a fresh preview's losses. Restoration after play is guarded;
its presence is not a promise to restore every discarded value. Use each loss's
`restorable`, and never claim a byte-exact full-save round trip after gameplay.

## Structured actions

Player sentences never contain command-line flags, internal policy terms or filesystem
paths. Filenames are basenames. The page renders sentences verbatim and uses `actions`
to offer controls. The CLI appends flag hints from the same actions. Debug information
is available only in `reportArtifact` (its JSON includes `technical`), not page fields.
Inspection's `campaignSource` is an eligibility field name, not player copy.

`Action.kind` is one of the following values. All actions are plain objects; omitted
`actions` means none. Refusals always have an array, including an empty one.

| Kind | Additional fields | Page control / occurrence |
|---|---|---|
| `choose_snes_version` | `value: "usa" | "japan"` or `values: ["usa", "japan"]` | Version picker; assumed-USA warning or unreadable-name refusal. |
| `choose_ds_version` | `values: ["japan", "usa"]` | Ask Japanese DS versus USA/Europe DS for kana names; version refusal. |
| `enable_new_game_plus_unlock` | none | Offer the title-unlock checkbox; `newGamePlus.actions` when completion is proven and the destination title is locked. |
| `add_restoration_file` | `candidates: string[]` | File picker; `restorationFile.actions` if no earlier file was used, or restoration refusal. Browser candidates are empty because neighboring files cannot be discovered. |
| `choose_slot` | `role: "source"` or `"destination"` | Select a saved slot in the named file; empty/invalid-slot refusal. |
| `run_without_preview` | none | Convert/download button; top-level preview actions. |
| `replace_output` | none | CLI-only existing-output refusal; browser uses downloads. |
| `provide_steam_executable` | none | CLI-only Steam refusal; never in browser results. |
| `enable_restoration_files` | none | CLI-only disabled-restoration/strict-loss result; browser always enables them. |
| `allow_losses` | none | CLI-only strict-loss refusal after reviewing losses. |

Success and preview carry actions on `warnings[]`, `restorationFile`, and
`newGamePlus` as appropriate; `notes[]` currently carry none. The shared refusal
uses `refusal.actions`. See the real JSON below for every browser-reachable action:
forward (assumed SNES and add-restoration), preview (convert), kana-choice (DS
version), unreadable-version (SNES version), empty_slot (slot), ng-offer (unlock).
CLI-only examples cover replace, enable restoration, allow losses and executable.
Actions are suggestions; taking one should rerun inspection/preview before conversion.

## Enumerated player kinds

Display the supplied `what`/`text`/`message` verbatim; these sentences come from the
same modules as the CLI. The lists below describe the whole shared SNES/DS surface.
A label is not a promise that every value in a group transferred.

### Moved groups (`kind` → exact `what`)

| Kind | Supplied label | Suggested presentation |
|---|---|---|
| `names` | names | Moved list. |
| `resources` | gold and save counts | Moved list. |
| `party` | party | Moved list. |
| `characters` | character stats | Includes equipment; inspect losses too. |
| `inventory` | inventory | Ordinary counts replaced; shared campaign keys move. |
| `progress` | play time | Campaign location is also described by story. |
| `options` | battle and message settings | Button layout remains native. |
| `techs` | techniques | Learned shared techniques. |
| `story`, `campaign_story` | story and location | Source campaign progress. |
| `native` | shared story and inventory | Shared native state. |

### Kept and loss kinds

| Kind | Supplied player sentence(s) | Suggested presentation |
|---|---|---|
| `save_slots_kept` | The destination keeps its other save slots. | Kept list. |
| `settings_kept` | The destination keeps its button layout and platform-only settings. | Kept list. |
| `story_kept` | Kept from the destination: its story, location, available party and their techniques, key items, button layout and platform-only settings, and other save slots. | One consolidated keep-story row. |
| `party_kept` | The destination's party was kept with its story. | Retention, not an item loss. |
| `ds_records` | DS records stay on DS; the restoration file brings them back. | Loss row with restoration badge. Kept rows can instead carry a more specific destination-history sentence ("The output inherits from the destination save: …"; for a New Game+ source it begins "Beyond the finished game's Extras, the output also inherits from…"). |
| `arena` | Arena monster and training records stay on DS; the restoration file brings them back. / Arena monster and its training in progress stay on DS; the restoration file brings them back. | History loss. |
| `ds_areas` | Lost Sanctum and Dimensional Vortex progress stay on DS; the restoration file brings them back. | History loss. |
| `ds_only_item` | DS-only items stay on DS. | Item loss list with quantities. A kept row instead says: The destination's DS-only bag items stay. DS-only equipment displaced by the incoming equipment moves to the bag. |
| `equipment` | Some equipment cannot be used on the destination platform. | Item loss list. |
| `name_kept` | Names that cannot be represented were kept from the destination. | Name loss/retention row. |
| `save_count` | The save count was limited to the destination game's maximum. | Scalar loss. |
| `play_time` | Play time was limited to the destination game's maximum. | Scalar loss. |
| `gold` | Gold was limited to the destination game's maximum. | Scalar loss. |
| `bag_order` | SNES bag order is retained in the restoration file. | Return-trip note/loss row. |
| `inventory` | Some inventory values were adjusted for the destination game. | Item loss. |
| `techs`, `settings_kept`, `other` | A value was adjusted to fit the destination game; see the report for details. | Generic loss fallback; inspect restorable flag. |

A retained `ds_records` row uses “The output inherits from the destination save: ”
followed by semicolon-separated present groups: “DS records: ” with a comma list
of explored maps, area list, music list, technique list, item list, bestiary,
Extras unlocks, endings log, DS event records and clear count; “Arena: monster
present” or “Arena: training state”, optionally followed by “, training in
progress”; and “Lost Sanctum / Dimensional Vortex progress”. Only present groups
appear. These history-specific sentences are supplied by the shared plan, not
regenerated by the page. The shared vocabulary reserves `ds_areas`, `arena`, etc. even when a
particular fixture produces no rows of that kind.

### Warnings and notes

`warnings[].kind` is always `input_warning`; its `text` is one of the following
families. These are informative, not a second refusal classification:

- “USA SNES is assumed. Choose Japan for a Japanese Super Famicom save.”
- “A selected save has names outside the validated text formats. USA/Japan SNES and USA/Europe/Japan DS are validated; its region is unconfirmed.”
- “This checkpoint transfer has limited validation.”
- “Only the tested cat and candy history transfers.”
- “Some later household interactions are unverified.”
- “Only tested early fair saves transfer points.”
- “The destination keeps its fair history and trial choices.”
- “The source shows no completed game; converted without the unlock.”
- “Names use the destination game's text style.”
- “The destination keeps its platform-only history and save records.”
- Native unusual-technique warnings retain the sentence describing that save.
- Steam-only reports can additionally warn about tested-save scope and completed-game progress; the browser does not accept Steam inputs.

`notes[].kind` is `ds_gates`, with text: “DS bonus areas open as the shared story
reaches the Black Omen. The destination keeps its bonus-area quest and chest
progress.” Present as context, not as a claim to have completed bonus quests.
An SNES → DS conversion of a New Game+ save adds a `ds_records` note: “This save is
in New Game+, so the game was finished. The DS Extras now show a finished game: clear
count N, the story movies, the music list and the entries every ending unlocks. An SNES
save does not record which ending you saw, so the Ending Log, the ending movies and
Magus's Extras entry stay as the destination had them.” The same sentence appears in
`text` as a `Note:` line, and the kept line then reads “Extras beyond the finished
game's” instead of “Extras”.
Unknown planner messages remain technical and are not automatically shown.

### Refusals and recovery

| Kind | Player message / variation | Page recovery |
|---|---|---|
| `ds_only_area` | This save was made inside a DS-only area (Arena of the Ages, Lost Sanctum or Dimensional Vortex). Leave the area, save on the world map or at another save point, and convert that save. | Ask for a new save outside the area. |
| `damaged_bag` | The item bag in this save is damaged: N entries have a missing item or a quantity outside 1-99. The game itself does not produce this. | Choose an undamaged save. |
| `restoration_file` | The restoration file could not be used. [binding reason] | Choose the matching earlier file, or explicitly remove it and preview again. Reasons: other direction; different save/slot; a file written during New Game+ whose save has a lower play time; unmatched history; unreadable file. |
| `same_platform` | Both files are from the same platform. Choose one SNES save and one DS save. | Replace one file. Browser supports only SNES/DS. |
| `empty_slot` | The selected slot is empty. | Choose a saved slot. Generic early form: The selected slot is empty. |
| `invalid_slot` | No usable save in this slot (never saved, or unreadable). Or a role/slot-specific unusable/checksum sentence. | Save again in game; choose a saved slot 1–3. |
| `save_point` | Save on the world map or at an in-game save point before converting. | Ask for that save. |
| `story_position` | This story position is beyond the supported adventure. | Use a supported save or deliberately preview keep-destination-story. |
| `save_record` | This file does not contain a recognized Chrono Trigger save record. | Choose a complete battery save. |
| `wrapper` | Export a raw battery save from the emulator before converting. | Export raw, or choose a valid `.dsv`. |
| `techniques` | Technique data is inconsistent. Save again in the source game, then retry. | New in-game source save. |
| `version` | Supplied version/name or kana-choice explanation; names the matching version and required choice. | Use inspection's suggested version or ask the kana destination question; preview again. |
| `conversion` | The conversion could not be completed with these files and choices. | Show the message and preserve inputs. |

The shared envelope also reserves CLI-only `output_exists`, `output_conflict`,
`strict_loss`, `steam_gate`. They are **unreachable through the documented browser
options**: each call has fresh virtual output paths, no strict option, and no
Steam adapter. Their messages respectively say “The output already exists.”,
name the path conflict, “This trip would lose values that cannot be restored.”,
or explain the particular Steam gate. Never add a browser overwrite question for
these identifiers. `nextStep` and `actions` describe recovery without CLI syntax.
Do not replace supplied sentences with a divergent page-only translation of the
conversion rules. Command-line hints are added only by the CLI renderer.

## Real response examples

The following JSON projections were generated by the scratch replay scripts from
owner corpus saves. Raw save/restoration bytes are deliberately excluded from this
tracked document. Artifact examples replace `bytes` with `byteLength` **only in
these examples**; actual API artifacts always contain a `Uint8Array`. Technical
report internals are omitted, not an additional page API. Synthetic mutations for
refusals absent from the native corpus are labelled. No local machine paths are
needed to build a page.

### load()

```json
{
  "version": "1.1.0"
}
```

### inspect() — native opening SNES save

```json
{
  "ok": true,
  "platform": "snes",
  "wrapper": "raw",
  "titleNewGamePlusUnlocked": false,
  "slots": [
    {
      "index": 1,
      "state": "saved",
      "party": [
        "Crono"
      ],
      "leaderLevel": 1,
      "playtime": "00:02",
      "saveCount": 1,
      "gold": 400,
      "counter": "0x03",
      "chapter": null,
      "location": "world",
      "newGamePlus": false,
      "finishedGame": false,
      "destination": {
        "ok": true,
        "problems": []
      },
      "completionProven": false,
      "campaignSource": {
        "ok": true,
        "problems": []
      },
      "keepStorySource": {
        "ok": true,
        "problems": []
      },
      "versionCheck": {
        "namesContainKana": false,
        "suggestedVersion": null,
        "readableVersions": [
          "usa",
          "japan"
        ],
        "dsLanguage": null,
        "signals": [],
        "ok": true,
        "problems": [],
        "detail": null
      }
    },
    {
      "index": 2,
      "state": "invalid",
      "party": [],
      "leaderLevel": null,
      "playtime": null,
      "saveCount": null,
      "gold": null,
      "counter": null,
      "chapter": null,
      "location": null,
      "newGamePlus": false,
      "finishedGame": false,
      "destination": {
        "ok": false,
        "problems": [
          "No usable save in this slot (never saved, or unreadable)."
        ]
      },
      "completionProven": false,
      "campaignSource": {
        "ok": false,
        "problems": [
          "No usable save in this slot (never saved, or unreadable)."
        ]
      },
      "keepStorySource": {
        "ok": false,
        "problems": [
          "No usable save in this slot (never saved, or unreadable)."
        ]
      },
      "versionCheck": {
        "ok": null,
        "problems": [],
        "detail": null,
        "signals": []
      }
    },
    {
      "index": 3,
      "state": "invalid",
      "party": [],
      "leaderLevel": null,
      "playtime": null,
      "saveCount": null,
      "gold": null,
      "counter": null,
      "chapter": null,
      "location": null,
      "newGamePlus": false,
      "finishedGame": false,
      "destination": {
        "ok": false,
        "problems": [
          "No usable save in this slot (never saved, or unreadable)."
        ]
      },
      "completionProven": false,
      "campaignSource": {
        "ok": false,
        "problems": [
          "No usable save in this slot (never saved, or unreadable)."
        ]
      },
      "keepStorySource": {
        "ok": false,
        "problems": [
          "No usable save in this slot (never saved, or unreadable)."
        ]
      },
      "versionCheck": {
        "ok": null,
        "problems": [],
        "detail": null,
        "signals": []
      }
    }
  ]
}
```

### convert() — native SNES to DS

```json
{
  "tool": {
    "name": "ct-convert",
    "version": "1.1.0"
  },
  "status": "converted",
  "direction": "snes-to-ds",
  "source": {
    "file": "baseline.srm",
    "platform": "snes",
    "version": "usa",
    "slot": 1
  },
  "destination": {
    "file": "native-pre-fair.sav",
    "platform": "ds",
    "version": "usa",
    "slot": 1
  },
  "output": {
    "file": "native-pre-fair-continued.sav",
    "format": "raw",
    "loadSlot": 1,
    "loadInstruction": "Load slot 1; check your party and inventory, then save and reload in game."
  },
  "moved": [
    {
      "kind": "names",
      "what": "names"
    },
    {
      "kind": "resources",
      "what": "gold and save counts"
    },
    {
      "kind": "party",
      "what": "party"
    },
    {
      "kind": "characters",
      "what": "character stats"
    },
    {
      "kind": "inventory",
      "what": "inventory"
    },
    {
      "kind": "progress",
      "what": "play time"
    },
    {
      "kind": "options",
      "what": "battle and message settings"
    },
    {
      "kind": "techs",
      "what": "techniques"
    },
    {
      "kind": "story",
      "what": "story and location"
    }
  ],
  "kept": [
    {
      "kind": "save_slots_kept",
      "what": "The destination keeps its other save slots."
    },
    {
      "kind": "settings_kept",
      "what": "The destination keeps its button layout and platform-only settings."
    }
  ],
  "losses": [],
  "warnings": [
    {
      "kind": "input_warning",
      "text": "USA SNES is assumed. Choose Japan for a Japanese Super Famicom save.",
      "subject": "source",
      "actions": [
        {
          "kind": "choose_snes_version",
          "value": "japan"
        }
      ]
    }
  ],
  "notes": [
    {
      "kind": "ds_gates",
      "text": "DS bonus areas open as the shared story reaches the Black Omen. The destination keeps its bonus-area quest and chest progress."
    }
  ],
  "restorationFile": {
    "written": true,
    "used": null,
    "candidates": [],
    "note": "No restoration file from an earlier conversion was added, so this is treated as a first trip. If this save came from the other version before, add its restoration file and convert again.",
    "actions": [
      {
        "kind": "add_restoration_file",
        "candidates": []
      }
    ]
  },
  "newGamePlus": {
    "completionProven": false,
    "titleUnlocked": false,
    "carried": false,
    "text": "Not requested.",
    "actions": []
  },
  "refusal": null,
  "text": "Wrote native-pre-fair-continued.sav (raw DS save).\nRestoration file written: native-pre-fair-continued.sav.restoration.json (it holds what this version cannot store, for the return trip).\nMoved: names, gold and save counts, party, character stats, inventory, play time, battle and message settings, techniques, story and location.\nKept from the destination: its DS-only content (Arena, Lost Sanctum, Extras), its button layout and platform-only settings, its other save slots.\nNo restoration file from an earlier conversion was added, so this is treated as a first trip. If this save came from the other version before, add its restoration file and convert again.\nNote: USA SNES is assumed. Choose Japan for a Japanese Super Famicom save.\nLoad slot 1; check your party and inventory, then save and reload in game.",
  "actions": [],
  "versionSignals": [
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 1,
      "reason": "assumed_version"
    }
  ],
  "outputArtifact": {
    "filename": "native-pre-fair-continued.sav",
    "byteLength": 65536
  },
  "restorationArtifact": {
    "filename": "native-pre-fair-continued.sav.restoration.json",
    "byteLength": 3490
  },
  "reportArtifact": {
    "filename": "native-pre-fair-continued.sav.report.json",
    "byteLength": 67674
  }
}
```

### convert(..., {preview: true})

```json
{
  "status": "preview",
  "output": {
    "file": "native-pre-fair-continued.sav",
    "format": "raw",
    "loadSlot": 1,
    "loadInstruction": "Load slot 1; check your party and inventory, then save and reload in game."
  },
  "text": "Would write native-pre-fair-continued.sav (raw DS save).\nPreview: names, gold and save counts, party, character stats, inventory, play time, battle and message settings, techniques, story and location.\nKept from the destination: its DS-only content (Arena, Lost Sanctum, Extras), its button layout and platform-only settings, its other save slots.\nNo restoration file from an earlier conversion was added, so this is treated as a first trip. If this save came from the other version before, add its restoration file and convert again.\nNote: USA SNES is assumed. Choose Japan for a Japanese Super Famicom save.\nPreview only: no save or restoration file written. Convert to a new copy, then load slot 1; check your party and inventory, then save and reload in game.",
  "outputArtifact": null,
  "restorationArtifact": null,
  "reportArtifact": {
    "filename": "native-pre-fair-continued.sav.report.json",
    "byteLength": 58200
  }
}
```

### Refusal: ds_only_area

```json
{
  "status": "refused",
  "refusal": {
    "kind": "ds_only_area",
    "message": "This save was made inside a DS-only area (Arena of the Ages, Lost Sanctum or Dimensional Vortex). Leave the area, save on the world map or at another save point, and convert that save.",
    "nextStep": "Leave the DS-only area and save on the world map or at another save point.",
    "actions": []
  },
  "versionSignals": [
    {
      "kind": "version",
      "role": "destination",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 1,
      "reason": "assumed_version"
    }
  ]
}
```

### Refusal: damaged_bag

```json
{
  "status": "refused",
  "refusal": {
    "kind": "damaged_bag",
    "message": "The item bag in this save is damaged: 173 entries have a missing item or a quantity outside 1-99. The game itself does not produce this.",
    "nextStep": "Use an undamaged in-game save.",
    "actions": []
  },
  "versionSignals": [
    {
      "kind": "version",
      "role": "destination",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 1,
      "reason": "assumed_version"
    }
  ]
}
```

### Refusal: restoration_file

```json
{
  "status": "refused",
  "refusal": {
    "kind": "restoration_file",
    "message": "The restoration file could not be used. It belongs to the other conversion direction.",
    "nextStep": "Choose the restoration file from this save's earlier conversion.",
    "actions": [
      {
        "kind": "add_restoration_file",
        "candidates": []
      }
    ]
  },
  "versionSignals": [
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 1,
      "reason": "assumed_version"
    }
  ]
}
```

### Refusal: invalid_slot

```json
{
  "status": "refused",
  "refusal": {
    "kind": "invalid_slot",
    "message": "The source slot 3 is unusable.",
    "nextStep": "Save again in the game, then choose a saved slot.",
    "actions": [
      {
        "kind": "choose_slot",
        "role": "source"
      }
    ]
  },
  "versionSignals": [
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": "japan",
      "slot": 3,
      "reason": "name_encoding"
    },
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 3,
      "reason": "assumed_version"
    }
  ]
}
```

### Refusal: same_platform

```json
{
  "status": "refused",
  "refusal": {
    "kind": "same_platform",
    "message": "Both files are from the same platform. Choose one SNES save and one DS save.",
    "nextStep": "Choose a file from another platform.",
    "actions": []
  },
  "versionSignals": []
}
```

### Refusal: save_record

```json
{
  "status": "refused",
  "refusal": {
    "kind": "save_record",
    "message": "This file does not contain a recognized Chrono Trigger save record.",
    "nextStep": "Choose a complete in-game battery save.",
    "actions": []
  },
  "versionSignals": []
}
```

### Refusal: version

```json
{
  "status": "refused",
  "refusal": {
    "kind": "version",
    "message": "These names use kana. Choose Japanese DS to carry them, or USA/Europe DS to keep the destination names.",
    "nextStep": "Choose the matching game version and retry.",
    "actions": [
      {
        "kind": "choose_ds_version",
        "values": [
          "japan",
          "usa"
        ]
      }
    ]
  },
  "versionSignals": [
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": "japan",
      "slot": 1,
      "reason": "name_encoding"
    },
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 1,
      "reason": "assumed_version"
    }
  ]
}
```

### Refusal: empty_slot

```json
{
  "status": "refused",
  "refusal": {
    "kind": "empty_slot",
    "message": "The source slot 2 is empty.",
    "nextStep": "Save again in the game, then choose a saved slot.",
    "actions": [
      {
        "kind": "choose_slot",
        "role": "source"
      }
    ]
  },
  "versionSignals": []
}
```

### Refusal: save_point (labelled mutation of corpus input)

```json
{
  "status": "refused",
  "refusal": {
    "kind": "save_point",
    "message": "Save on the world map or at an in-game save point before converting.",
    "nextStep": "Save on the world map or at an in-game save point, then retry.",
    "actions": []
  },
  "versionSignals": [
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 1,
      "reason": "assumed_version"
    }
  ]
}
```

### Refusal: story_position (labelled mutation of corpus input)

```json
{
  "status": "refused",
  "refusal": {
    "kind": "story_position",
    "message": "This story position is beyond the supported adventure.",
    "nextStep": "Choose a save from a supported story position.",
    "actions": []
  },
  "versionSignals": [
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 1,
      "reason": "assumed_version"
    }
  ]
}
```

### Refusal: techniques (labelled mutation of corpus input)

```json
{
  "status": "refused",
  "refusal": {
    "kind": "techniques",
    "message": "Technique data is inconsistent. Save again in the source game, then retry.",
    "nextStep": "Save again in the source game, then retry.",
    "actions": []
  },
  "versionSignals": [
    {
      "kind": "version",
      "role": "source",
      "platform": "snes",
      "chosenVersion": "usa",
      "suggestedVersion": null,
      "slot": 1,
      "reason": "assumed_version"
    }
  ]
}
```

### Refusal: wrapper (labelled mutation of corpus input)

```json
{
  "status": "refused",
  "refusal": {
    "kind": "wrapper",
    "message": "Export a raw battery save from the emulator before converting.",
    "nextStep": "Export a complete raw battery save.",
    "actions": []
  },
  "versionSignals": []
}
```

### CLI-only refusal: output_exists

```json
{
  "status": "refused",
  "refusal": {
    "kind": "output_exists",
    "message": "The output already exists.",
    "nextStep": "Choose a fresh output path or replace the existing output.",
    "actions": [
      {
        "kind": "replace_output"
      }
    ]
  }
}
```

### CLI-only refusal: strict_loss

```json
{
  "status": "refused",
  "refusal": {
    "kind": "strict_loss",
    "message": "This trip would lose values that cannot be restored.",
    "nextStep": "Enable restoration files, or allow losses after reviewing them.",
    "actions": [
      {
        "kind": "enable_restoration_files"
      },
      {
        "kind": "allow_losses"
      }
    ]
  }
}
```

### CLI-only refusal: steam_gate

```json
{
  "status": "refused",
  "refusal": {
    "kind": "steam_gate",
    "message": "Steam conversions require a real DS save and your own supported game executable.",
    "nextStep": "Use a DS save for the intermediate trip.",
    "actions": [
      {
        "kind": "provide_steam_executable"
      }
    ]
  }
}
```

### CLI-only refusal: output_conflict

```json
{
  "status": "refused",
  "refusal": {
    "kind": "output_conflict",
    "message": "The output conflicts with an input or another output.",
    "nextStep": "Choose a fresh output path and keep your input files.",
    "actions": []
  }
}
```

### Fallback conversion refusal (invalid option on real corpus saves)

```json
{
  "status": "refused",
  "refusal": {
    "kind": "conversion",
    "message": "The conversion could not be completed with these files and choices.",
    "nextStep": "Check the detailed report and choose a supported in-game save.",
    "actions": []
  }
}
```

### kana-choice

```json
{
  "status": "refused",
  "refusal": {
    "kind": "version",
    "message": "These names use kana. Choose Japanese DS to carry them, or USA/Europe DS to keep the destination names.",
    "nextStep": "Choose the matching game version and retry.",
    "actions": [
      {
        "kind": "choose_ds_version",
        "values": [
          "japan",
          "usa"
        ]
      }
    ]
  },
  "losses": [],
  "restorationFile": {
    "written": false,
    "used": null,
    "candidates": [],
    "note": null
  },
  "newGamePlus": {
    "completionProven": null,
    "titleUnlocked": null,
    "carried": false,
    "text": null
  }
}
```

### kana-non-jp

```json
{
  "status": "converted",
  "refusal": null,
  "losses": [
    {
      "kind": "name_kept",
      "what": "Names that cannot be represented were kept from the destination.",
      "restorable": true
    }
  ],
  "restorationFile": {
    "written": true,
    "used": null,
    "candidates": [],
    "note": "No restoration file from an earlier conversion was added, so this is treated as a first trip. If this save came from the other version before, add its restoration file and convert again.",
    "actions": [
      {
        "kind": "add_restoration_file",
        "candidates": []
      }
    ]
  },
  "newGamePlus": {
    "completionProven": false,
    "titleUnlocked": false,
    "carried": false,
    "text": "Not requested.",
    "actions": []
  }
}
```

### ng-offer

```json
{
  "status": "converted",
  "refusal": null,
  "losses": [
    {
      "kind": "save_count",
      "what": "The save count was limited to the destination game's maximum.",
      "restorable": true
    }
  ],
  "restorationFile": {
    "written": true,
    "used": null,
    "candidates": [],
    "note": "No restoration file from an earlier conversion was added, so this is treated as a first trip. If this save came from the other version before, add its restoration file and convert again.",
    "actions": [
      {
        "kind": "add_restoration_file",
        "candidates": []
      }
    ]
  },
  "newGamePlus": {
    "completionProven": true,
    "titleUnlocked": false,
    "carried": false,
    "text": "New Game+ title unlock was not carried. You can carry the completed game's unlock.",
    "actions": [
      {
        "kind": "enable_new_game_plus_unlock"
      }
    ]
  }
}
```

### ng-taken

```json
{
  "status": "converted",
  "refusal": null,
  "losses": [
    {
      "kind": "save_count",
      "what": "The save count was limited to the destination game's maximum.",
      "restorable": true
    }
  ],
  "restorationFile": {
    "written": true,
    "used": null,
    "candidates": [],
    "note": "No restoration file from an earlier conversion was added, so this is treated as a first trip. If this save came from the other version before, add its restoration file and convert again.",
    "actions": [
      {
        "kind": "add_restoration_file",
        "candidates": []
      }
    ]
  },
  "newGamePlus": {
    "completionProven": true,
    "titleUnlocked": true,
    "carried": true,
    "text": "The game was finished, so this file's title screen now offers New Game +.",
    "actions": []
  }
}
```

### return-restoration

```json
{
  "status": "converted",
  "refusal": null,
  "losses": [],
  "restorationFile": {
    "written": true,
    "used": {
      "file": "native-pre-fair-continued.sav.restoration.json",
      "restoredCount": 1
    },
    "candidates": [],
    "note": "Restoration file used: native-pre-fair-continued.sav.restoration.json; 1 value restored.",
    "actions": []
  },
  "newGamePlus": {
    "completionProven": false,
    "titleUnlocked": false,
    "carried": false,
    "text": "Not requested.",
    "actions": []
  }
}
```


## Build, deploy and verification

```sh
uv run python scripts/build_web.py
uv run python -m http.server 8781 --bind 127.0.0.1 --directory dist-web
```

The build replaces ignored `dist-web/`, copies `web/` except `DESIGN.md`, builds
the wheel and writes its version/filename/SHA-256 manifest. It does not deploy.
Engine assets resolve relative to the script, so subdirectory hosting works.
Do not put private saves in `web/` or `dist-web/`. Rebuild all assets together;
stale manifests or mismatched wheels refuse to initialize.

Serve ordinary static assets over HTTPS. No server Python, database or
cross-origin isolation is needed. A restrictive CSP must allow same-origin module
workers, the checked Blob module, pinned CDN script/fetch origins, and WebAssembly
compilation (`wasm-unsafe-eval`). A complete offline bundle is not built.

Current hosting uses the static Vercel project `chrono-trigger-save-transport`.
The deploy folder and secret wrapper live **outside git**. The established
operator sequence is:

```sh
uv run python scripts/build_web.py
rsync -a --delete --exclude .vercel dist-web/ ~/workspace/chrono-trigger-save-transport-deploy/
cd ~/workspace/chrono-trigger-save-transport-deploy
with-secret vercel -- vercel deploy          # preview
with-secret vercel -- vercel deploy --prod   # production, separate release action
```

Keep the project disconnected from Git. Never deploy the repository root: it is
not the assembled site, and previously caused a production 404. The external
folder retains `.vercel/`; credentials come from the owner's wrapper, never this
repository. This API work performs no deployment and changes no live site.

See [engine validation](browser-engine-api-validation.md) and
[its machine-readable evidence](../../data/browser_engine_api_validation.json)
for measured load size/time, exact byte comparisons and replay instructions.
Tests cover the Python adapter; the headless proof loads the built wheel in
Chromium and calls this API directly, independent of any page. That proof
checks runtime transport and bytes; it does not establish gameplay continuation.
The page itself was checked through this API in Chromium, Firefox and WebKit
(byte parity with the CLI, refusals, keyboard and WCAG checks): see
[page validation](m49-page-validation.md). Real phones, Safari proper and screen
readers were not verified.

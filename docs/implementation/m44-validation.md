# M44 — player CLI and browser engine signals

November 15, 2026. [Machine record](../../data/m44_validation.json) contains
26 before/after scenarios, commands, exit codes and messages against baseline
`8e33727`. Native inputs: `fair_pre`, independent Japanese SFC kana, European DS
New Game+. Corruption/empty/tech/name/off-point cases are labelled edits of corpus
copies; the `.dsv` cases wrap a real corpus payload. Payloads and the copied local
browser tools remain under ignored `local-data/runtime-probe/audit-20261115/cli-ux/`.

| Case | Before | After |
|---|---|---|
| Dry run | 8,549 lines of plan JSON | Short player summary; `--print-plan` retains JSON |
| Existing save/report/restoration file | Replaced | Exit 2; fresh path or `--force` |
| Renamed restoration file | Not found | Exactly one content/slot/lineage match announced and used |
| Direction/slots/output omitted | Required flags / missing command | `convert SOURCE DESTINATION`; unique usable slots and named output announced |
| `.dsv` source | Worked without strict wrapper validation | Direct supported input; malformed footer refuses |
| Wrapped template → `.sav` name | No format explanation | Explicit “DeSmuME .dsv wrapped” message |
| Wrong SNES source encoding | Misleading keep-story advice | Exact `--snes-version japan` fix; omission selects unique readable encoding |
| Checksum / off-point / names / tech | Format/admission vocabulary | Root cause and next action; destination terminology |
| Completed source → locked title | Silent | Explains `--unlock-new-game-plus`; no automatic unlock |

Output transactions retain atomic staging and rollback. Existing interruption
and rollback tests now explicitly request `--force` when replacing originals.
Restoration counts include only entries actually restored. Losses are printed
without requiring a JSON report. USA/EU DS share a policy; slot language supplies
a clue, with an explicit choice needed only for ambiguous incoming kana.

The unchanged page design passed the copied local e2e against `dist-web`:
both Japanese-SFC flows matched CLI bytes, with no browser errors or non-GET
requests. Frozen release qualification: **1,040/1,040**, `passed=true`,
`complete=true`; no freezes changed. T0 results are recorded in the JSON.

Designer handoff: inspect `versionCheck.suggestedVersion`, `readableVersions`,
`dsLanguage`, `dsVersionRequiredForKana` and `completionProven`. Summary adds
`keptNames`, `keptDestinationStory`, `restorationNote`, `newGamePlusNotCarried`.
Names kept from the destination are excluded from moved names; keep-story party
losses use preservation wording; restoration captures label SNES bag order.
Mismatched restoration files and inconsistent-tech refusals expose their reason
in the main error. Wire the new notes and choices into the page; design files
were not edited.

No new gameplay, Windows or physical-device checks were performed. Existing
frozen checks establish byte behavior, not new in-game continuation evidence.

## Engine round 5 — November 15 audit

ENGINE5 changes player signals only (`web.py`, `cli_player.py`); no planner,
writer, freeze or page-design changes. Reproductions and browser payloads are in
ignored `runtime-probe/audit-20261115/engine5/` under the private data root.
The Sanctum save is refused during inspection and conversion with the leave-area
instruction. The damaged GameFAQs 18394 save reports **173** entries, including
all entries in technical detail (the writer's abbreviated error had only five).
The Frog native-point save delivers its named unusual-tech warning. Invalid
restoration uploads name the upload, with a plain binding/readability reason.
Losses expose native item IDs and source quantities without parsing prose;
keep-story techniques, party and key items are reported as kept.

The built page's real Python engine was exercised on these reproductions, the
late GameFAQs 22851 save, owner forward/reverse, kana names and finished EU DS.
The copied lead-origin e2e script, adapted for design round 8, matched fresh CLI
bytes in all six flows: both Japanese SFC refusal/fix flows, owner forward/reverse,
kana to USA DS, and title unlock. No console errors or non-GET network requests.
The engine probe verifies payloads; the existing design does not render every new
field. No gameplay, Firefox, Safari, physical-device or screen-reader verification.

Designer wiring (all names relative to an inspect slot or conversion response):

| Field | Type / example | When / action |
|---|---|---|
| `campaignSource.kind` | `"ds_only_area"` or `"damaged_bag"` | Refused campaign source; display its `problems` (one bag summary), keep `detail` technical |
| `campaignSource.count` | integer, `173` | Damaged bag entries; not a count of summary lines |
| `kind` | same refusal kinds, or `"restoration_file"` | Conversion failure; restoration kind enables Remove restoration file |
| `filename`, `reason` | `"my-return.json"`, plain sentence | Restoration failure; supplied basename, no temporary path or flags in `error` |
| `summary.warnings[]` | `{text, detail}` | Includes warning-level report issues, retaining character names; unknown warnings retain their wording |
| `summary.losses[]` | `{kind, field, what, detail, items?}` | Each actual loss; group by kind without parsing detail |
| `items[]` | `{name:"Master's Crown", id:8219, count:2}` | Item/equipment loss; integer native DS ID and source quantity (equipped piece = 1) |
| `summary.kept[]` | `{kind, field, what, detail, items?}` | Destination settings/content and intentional story-related retention; show in What stayed, deduplicate matching descriptions |
| `summary.notes[]` | `{kind:"ds_gates", text, detail}` | DS gate derivation; display as a note |
| `summary.newGamePlusNotCarried` | boolean | Replaces CLI sentence; `newGamePlusNotCarriedText` is a string when true, otherwise null |
| `versionCheck.namesContainKana` | boolean | Inspected SNES slot's actual decoded names, including inactive members and Epoch; use this with destination `dsLanguage` for the pre-conversion question |
| `summary.dsVersionRequiredForKana` | boolean | Per-conversion: actual incoming kana and destination slot language not Japanese; reverse and Latin/digit-only sources false |

Loss kinds: `ds_only_item`, `equipment`, `ds_records`, `arena`, `ds_areas`,
`name_kept`, `save_count`, `play_time`, `bag_order`, `party_kept`, `story_kept`,
`other`. `field` retains the exact canonical path. The old destination-only
`versionCheck.dsVersionRequiredForKana` is removed because inspection of that file
alone cannot answer it. Restoration discovery is filesystem-only CLI behavior;
the browser accepts explicit uploads and never searches neighboring files.

Final T0: exit 0 (`/tmp/engine5-t0-final.txt`); private 4,846 passed / 5 skipped,
without private data 3,451 passed / 1,400 skipped; 100% statement and branch
coverage in both runs. Release: `passed=true`, `complete=true`, 1,040/1,040,
no frozen cases changed. Leak scan passed.

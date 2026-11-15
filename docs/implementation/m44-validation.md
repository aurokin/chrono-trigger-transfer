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

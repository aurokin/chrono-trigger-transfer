# M47: command and summary consolidation

Work in progress, November 15, 2026. Machine record:
[data/m47_shape_validation.json](../../data/m47_shape_validation.json).

The first implementation stage moves the player wording and summary builders into
`saveconv.player_summary`. SNES/DS CLI conversions build their summary after recording
restoration-file use and output captures. The CLI prints its `text`, the JSON report
retains it under `technical.playerSummary`, and the browser consumes that payload. Browser version
signals remain additional inspection metadata. The existing parity test compares the
report and browser text and restoration contents in both directions, with and without
keeping the destination story. The damaged-bag explanation is no longer prefixed twice;
its underlying inventory diagnostics remain available.

Conversion code and profiles are unchanged. The frozen release check passes all 944
cases, complete, with zero unavailable. The 212-entry corpus sweep is identical to the
post-retirement sweep: 209 entries convert, three malformed DS bags refuse, and no
converted entry has a return-trip story, player, bag-content or shared-settings mismatch.
These are byte and canonical-state checks; no gameplay was performed.

The single command, renamed flags and restoration files, Steam
fold-in, keep-story inventory change, player documentation rewrite, real-save command
transcripts and Pyodide verification are still pending. The page design files have not
been edited. The current command surface remains available during this intermediate
stage; this record does not claim M47 completion.

The next stage publishes SNES/DS results at the report root: `tool`, `status`,
`direction`, `source`, `destination`, `output`, `moved`, `kept`, `losses`, `warnings`,
`notes`, `restorationFile`, `newGamePlus`, `refusal`, and `technical`. Slot numbers
are one-based; uninspected version facts are null. Preview refusals say `refused`,
and recognized pre-plan input refusals can produce a fresh requested report.
Transaction failures do not trigger a second attempt to write a report. Browser
conversion returns the envelope plus download artifacts (`outputArtifact`, `sidecar`,
`report`) and existing inspection metadata. The existing page expects output bytes
under `output`, so this intermediate API breaks it; design files remain untouched.

`player_refusals.classify_refusal` owns the common classification. Stable refusal
kinds are `ds_only_area`, `damaged_bag`, `restoration_file`, `same_platform`,
`output_exists`, `empty_slot`, `invalid_slot`, `save_point`, `story_position`,
`save_record`, `wrapper`, `steam_gate`, `techniques`, `version`, and `conversion`.
Other result-entry kinds are `names`, `resources`, `party`, `characters`, `inventory`,
`progress`, `techs`, `options`, `story`, `campaign_story`, `arena`, `ds_areas`,
`ds_records`, `ds_only_item`, `equipment`, `name_kept`, `save_count`, `play_time`,
`bag_order`, `party_kept`, `story_kept`, `other`, `input_warning`, and `ds_gates`.
These are identifiers, not sentences; text comes from the shared summary module.
Steam still uses its old report until the Steam integration stage. Browser legacy
summary/inspection metadata remains additive until the command/API migration.

Fresh envelope-stage checks reproduce the same 944 frozen release cases and exactly
match `shape/sweep-before.json` across all 212 rows (`shape/sweep-envelope.json`).
Preview format metadata uses the destination wrapper or explicit output override;
the existing wrapper/provenance test checks raw and DeSmuME previews and writes.
The JavaScript bridge transfers `outputArtifact`; `node --check web/engine.js` passes.
Built-wheel Pyodide execution is still unverified.

Envelope-stage T0 exits 0: 4,306 passed / five skipped with private data; 2,913
passed / 1,398 skipped without; both have 100% coverage. Log:
`/tmp/shape-t0-envelope-commit.txt`. This does not verify Pyodide execution.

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

Removal of the legacy command surface, Steam fold-in, keep-story inventory change,
player documentation rewrite, the remaining real-save command transcripts and Pyodide
verification are still pending. The page design files have not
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

Stage (b1) adds `ct-convert SOURCE DESTINATION` for SNES/DS, sharing the
existing direction, selected-slot and atomic-write implementations. Options use
`--preview`, `--report`, `--restoration-file`, `--no-restoration-file` and
`--strict`. Preview writes no files, including a requested report. Strict permits
restorable losses while refusing uncaptured ones; without a restoration file it
refuses all losses. New outputs pair with `<output>.restoration.json`; discovery
reads both suffixes without renaming historical evidence. `--out-format raw|dsv`
retains the existing raw-export/wrapped-output use cases. Legacy commands remain
only for the next migration stage. `shape/release-b1.json`: 944/944, complete, no
changed freezes. New tests cover both directions, wrappers, force, preview and
explicit restoration on the return trip.

Real corpus CLI runs (arguments, exit codes and output in the machine record) use
`fair-history-20260927/snes-runtime/baseline.srm` and
`fair-history-20260927/ds-runtime/native-pre-fair.sav`. Both directions select
slot 1 automatically. Each previews without writes, converts, refuses a repeated
output, succeeds with `--force`, and returns using the adjacent restoration file.
The 70 unique DS corpus files all classify as raw, with no ambiguous wrappers;
wrapped detection and output overrides are covered by synthetic behavior tests.
`shape/sweep-b1.json` exactly equals `shape/sweep-before.json` (212 rows).
No gameplay or built-wheel Pyodide execution was performed.

The suffix transition preserves the stale-pair refusal: even with `--force`,
`--no-restoration-file` cannot replace a save while leaving a matching legacy
restoration file beside it. A focused test exports, renames its restoration file
to the legacy suffix, retries with those flags, and checks the output is unchanged.
Wrapper overrides refuse a SNES destination rather than silently ignoring the flag.

Stage (b1) T0 exits 0 (`/tmp/shape-t0-b1-final-safe.txt`): 4,316 passed / five
skipped with private data; 2,923 passed / 1,398 skipped without it; both 100%
coverage. All ten focused positional-command tests pass. Legacy command removal
and the research/policy cleanup remain unimplemented, so this is a stage boundary,
not completion of stage (b) or M47.


Stage (b2) removes the `snes-to-ds`, `ds-to-snes` and `convert` grammar and its
old flags. SNES/DS behavior tests, browser invocation and the campaign smoke
script use positional inputs; browser completion hints and restoration downloads
use the new argument positions and suffix. Steam and research commands remain
for the next stages. CLI-only resolution loaders and wrapper overrides are gone;
core policy, decision and ambiguity machinery remains for stage (b3).

The migration retains atomic writes, interrupted-write recovery, input/output
alias guards, refusal/force behavior, selected-slot isolation, restoration discovery,
version handling, title unlocks and wrapper behavior. Preview assertions now require
no report file. Counts are test function definitions, including migration through
same-module helpers: 79 migrated, 19 removed, 1,262 kept unchanged, none added.
The machine record lists their names. Removed tests exercise retired flags,
printed plans, preview report files or explicit-command direction selection.

`shape/release-b2-final.json`: passed and complete, 944 cases, no changed freezes.
`shape/sweep-b2.json` equals the baseline JSON: 212 rows, 209 conversions,
three malformed DS bags refused, no return-state differences. The 531 focused
behavior checks passed before the final removal of two retired-policy help tests.
Built-wheel Pyodide, gameplay and the later stages remain unverified; the existing
page still needs its separately owned rebuild.

The first stable T0 run passed all 4,279 tests but exited 1 on coverage: eight
lines and six branch exits became unreachable when all conversion inputs passed
through inspection. Removed only duplicate validation/empty-slot fallbacks in
`cli_player`/`cli_identity` and the legacy-output branch in `cli_sidecar`'s
SNES/DS writer; the machine record lists each. Core policy machinery is untouched.

Final stage (b2) T0: exit 0, `/tmp/shape-t0-b2-final.txt`; private 4,279 passed /
five skipped, no-private 2,886 passed / 1,398 skipped, both 100% coverage.
Leak scan and diff checks pass. Stage (b2) is complete; (b3), Steam fold-in,
keep-story inventory changes and the final docs/Pyodide stage remain.

Stage (b3) deletes decision requests/applied decisions, override and bundle loaders,
interactive/fallback resolution, unused policy profiles/switches, report resolution
status and their schemas/tests. No shipping planner produces decision requests.
`ConversionPolicy` retains only loss refusal and restoration requirements: strict
without restoration refuses losses; strict with restoration requires every field
in a loss (including grouped losses) to have a capture. Capability profiles still
bound planner writes; issues, assumptions, losses and preservation records still
explain those writes. Concrete wrapper/bag ambiguity checks remain safety guards.

Research handlers move intact to `uv run python -m saveconv.research_cli --help`.
All eleven commands have callers in tests or documentation, so none is deleted.
Runtime sessions retain their existing `runtime_cli` module. The playthrough guide
now uses positional conversion. No research invocations were found in scripts/.
Release: 944 passing cases, passed/complete true, no freeze changes. Corpus sweep
JSON equals the baseline (212 rows, 209 conversions, three malformed bag refusals).

Stage (b3) T0: real exit 0 (`/tmp/shape-t0-b3-final.txt`), 100% coverage
with and without private data. Leak scan and diff checks pass.

Stage (c) folds DS/Steam into the positional command and removes the Steam
subcommands/legacy grammar. `--steam-exe` is required. Manual slot numbers retain
the native filename mapping (manual 4 is `save_20.bin`; Resume is excluded). A
single available manual file/slot and DS slot are defaulted and announced.
SNES/Steam refuses with the two-step instruction through a real DS save.
Steam uses the shared summary envelope and refusal classifier. Preview writes no
files; restoration uses the new suffix while legacy files remain readable.

The executable pin, all admission gates, companion bytes and snapshot return
policies are unchanged. Four real-output comparisons (native and archive input,
each direction) against the b3 CLI are byte-identical; hashes are in the machine
record. Private native/archive CLI round trips also pass. The 944-case release
check passes and is complete, with no freeze changes. Force retains the existing
output-root/alias protections and backs up replaced artifacts for rollback; tests
cover publishing and backup failures and identify retained originals if rollback
fails. Strict refuses Arena losses when restoration is disabled; captured Arena
losses remain restorable under the existing snapshot policy.

Default file output is placed outside a recognizable Steam save-folder root.
This is a safety-driven deviation from placing it directly beside the template;
the default name is unchanged and its path is announced. File inputs retain the
manual `save_NN.bin` naming guard, so install/copy a file output under its manual
filename before offering it as a source. Folder outputs can be used directly.
Final player/API documentation, inventory replacement and Pyodide checks remain.

The stable stage (c) private-data T0 pass has 4,261 tests and 100% coverage.
Unreachable validations removed after the fold-in: Steam's missing-output check
(default preparation owns it), duplicate ambiguous-wrapper refusal (inspection owns
it), legacy restoration output suffix branch and explicit-input/off conflict
(the new parser makes those choices exclusive). No tests were added to exercise
those unreachable branches. Steam retains its bounded story and wrapper behavior;
keep-story, title-unlock and wrapper overrides refuse for this pair.

Final stage (c) T0: real exit 0 (`/tmp/shape-t0-c-final-stable.txt`),
4,261 passed / five skipped with private data; 2,868 passed / 1,398 skipped
without it, both 100% coverage. Leak scan and diff checks pass.


Stage (d) routes both keep-destination-story profiles through the existing validated
source-exact bag planner. Ordinary shared counts replace the destination's counts;
consumed or sold stacks disappear. Destination key items and DS-only items remain.
The campaign profiles and their outputs are unchanged.

Captured every transport output before the change and compared entire files after
it. Exactly five frozen cases change, all in `default_profile_transport_cases.json`:

- `default-ds-to-snes-lucca-native`
- `default-snes-to-ds-post-marle-native`
- `default-ds-to-snes-post-marle-native`
- `default-snes-to-ds-rescue-onto-pre-frog`
- `default-ds-to-snes-rescue-onto-pre-frog`

The machine record lists each old/new hash and every changed absolute file offset.
Every changed byte is a selected-slot bag entry or its checksum. DS key entries,
entry padding and every other byte are unchanged. SNES destination key IDs/counts
are unchanged; the old reverse planner packed keys after ordinary items, whereas
the new one retains their original destination positions. Ordinary counts match
the source exactly in each case. Only these five freezes were regenerated.
Release check: passed/complete true, 944 cases, no unavailable cases.

Keep-story now rejects the three malformed `gamefaqs18394` bags, as campaign mode
already did. Character-invariant tests isolate character state by excluding bag
ownership in their fallback profiles. Synthetic round-trip fixtures now use valid
bags; opaque-merge unit tests use an explicit custom profile. This retains tests
of the legacy low-level planner without representing it as shipping behavior.

The five frozen cases already had source-equal ordinary counts: their count
expectations stay unchanged. Their output hashes change because of bag ordering.
Repeated-transfer tests exercise the behavioral difference with higher-count and
extra-item destination bags, in both directions and under both shipping modes.
The 212-row campaign sweep remains exactly equal to the pre-change baseline:
209 conversions, three malformed bags refused, no return-state differences.

Stage (d) final T0: real exit 0 (`/tmp/shape-t0-d-stable.txt`), 4,265 passed /
five skipped with private data; 2,872 passed / 1,398 skipped without it, both
100% coverage. Leak scan and diff checks pass. Polish (all seven lead findings,
version wording and transcripts) and final documentation/Pyodide proofs remain
unimplemented. No page design files, gameplay or deployment were touched.

## Stage p: player wording and result polish

The player result now groups retained settings as one `settings_kept` entry with
`details`, omits identical description/detail pairs, and groups losses without
repeating item rows. Retained story and other slots have explicit entries. The
single enumerated public kind list is `PlayerKind` in
`src/saveconv/player_result.py` (`PLAYER_KINDS` is derived from it), covering move,
kept, loss, warning, note and refusal entries. It adds `settings_kept`,
`save_slots_kept`, `gold`, `native`, `techs`, `strict_loss` and `output_conflict` to
the earlier documented kinds; `techs` classifies retained technique values too.

Relative file arguments remain relative in JSON. Absolute file arguments become
filenames, including in nested technical provenance; absolute Unix paths inside
technical explanations are redacted too. Package metadata supplies `tool.version`
(the development package remains 1.1.0; the lead owns the 1.2.0 release bump).

CLI help describes every option and uses PATH for report/restoration arguments.
Input detection precedes output/restoration announcements, then moves, retained
state and losses, then the loading instruction. The USA assumption appears once
in ordinary words. Preview says no files were written and tells the player to run
again before loading. Damaged bags and restoration refusals no longer repeat
technical diagnoses; JSON retains them. DS name refusals give DS advice. Steam
scope warnings and New Game+ explanations come from the shared summary, including
the browser's optional-unlock text. Grouped history losses are restorable only
when all required captures exist.

The scratch transcripts compare d867607 with stage p on the real corpus and the
native Japanese SFC evidence save, including default output names, both Steam
hops with the locally available pinned executable, and direct SNES/Steam refusals.
29 reports were checked for enumerated kinds, duplicate rows, structured items
and next steps, and absolute-path disclosure. Preview intentionally writes no
report. No naturally unreadable names or saves off both the world map and a save
point were found in the corpus; the real Japanese save with an incorrect USA
selection exercises the version refusal, and synthetic unit fixtures cover
unreadable names. Sixteen corresponding converted outputs are byte-identical to
d867607. The release result equals stage d's complete JSON: 944 pass, no failures
or unavailable cases. No freezes changed. Transcript text and final API examples
are left to stage e; scratch paths and hashes are in the JSON evidence.

Stage-p T0 exited 0: 4,268 passed / 5 skipped with private data, 2,875 passed /
1,398 skipped without it; both runs reached 100% coverage. Leak and diff checks pass.

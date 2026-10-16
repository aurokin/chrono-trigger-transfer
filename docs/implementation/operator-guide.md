# Operator Guide

Use this guide to preview and write one selected save slot in either direction.
The converter transfers partial player state into an existing destination save;
story and location normally come from that template. For what has actually been
played and validated, start with [project status](../overview/project-status.md).
For planned work, see the [roadmap](../overview/roadmap.md).

Read in order for a first conversion, or jump to:

- [Preview and write](#preview-and-write): inputs, profiles and both directions.
- [Read the report](#report-shape): losses, preservation and continuation labels.
- [Restoration sidecars](#restoration-sidecars): lost values across return trips.
- [Story transport report](#story-transport-report-stage-0): report-only story checks.
- [Choose a catalog template](#rank-curated-ds-templates): optional forward automation.
- [Source-exact inventory](#source-exact-ordinary-inventory-profiles),
  [experimental checkpoints](#opt-in-cathedral-checkpoint-profiles) and
  [experimental story history](#experimental-story-history-stage-1a) and
  [story crossing](#experimental-story-crossing-stages-2a-and-2b): narrower contracts.
- [Research and validation](#offline-inventory-fixture-validation): fixture checks and developer tools.

## Preview and write

Run `uv sync` from the repository root first; Python 3.13 or newer is required. All paths
below are placeholders and all slot numbers are **1-based, from 1 through 3**.
Use raw SNES `.srm` and DS `.sav` saves. The forward command also accepts a
DeSmuME `.dsv` template and preserves its wrapper by default. The reverse command
expects a raw DS save. It does not detect or validate a `.dsv` wrapper; it reads
the raw image at the start of the file.

Choose a destination template whose story/location you want to retain. Preview
with the same profile you intend to use for the write:

```sh
uv run ct-convert snes-to-ds \
  --snes source.srm --snes-slot 1 \
  --ds-template template.sav --ds-slot 1 \
  --target-profile chrono_trigger.ds.default \
  --dry-run --json-report forward.report.json

uv run ct-convert ds-to-snes \
  --ds source.sav --ds-slot 1 \
  --snes-template template.srm --snes-slot 1 \
  --target-profile chrono_trigger.snes.default \
  --dry-run --json-report reverse.report.json
```

Inspect the report for losses, preserved fields and unresolved decisions. To
write the reviewed plan, rerun the same command replacing `--dry-run` with
`--out result.sav` (forward) or `--out result.srm` (reverse). A dry run can write a
JSON report; it does not write a converted save. Keep the original inputs and
load the result in the destination game, then make a normal save and reload it.
Successful parsing alone does not establish that gameplay continues correctly.

### Choose the write surface deliberately

| Command or profile | Behavior |
|---|---|
| Manual `snes-to-ds` without `--target-profile` | Uses `chrono_trigger.ds.safe_v1`: names, gold/save count and guarded party order only. |
| `chrono_trigger.ds.default` | Adds confirmed characters/techs, time and ordinary inventory merging. `chrono_trigger.ds.safe_v2` is a compatibility alias. |
| `ds-to-snes` without `--target-profile` | Uses `chrono_trigger.snes.default`: confirmed shared player state and replacement of shared ordinary inventory, with template keys preserved. |
| `auto-snes-to-ds` | Uses `chrono_trigger.ds.default` and chooses a curated template subject to selection policy; requires local catalog save payloads. |
| Either `source_inventory` profile | Source-exact ordinary quantities, including zero; stricter inventory rejection rules below. |
| `*_experimental` profiles | Only exact admitted save families and their documented coupled writes; never a general progression switch. |

Profile names are destination-specific. In particular,
`chrono_trigger.snes.safe_v1` is a legacy no-write scaffold, not the reverse
counterpart of the forward conservative profile. `ds-to-snes-report` is also a
separate, narrower template-free report workflow; use `ds-to-snes --dry-run`
with the actual template to preview a real reverse conversion.

## Current fidelity boundary

The default profiles transfer current/base/effective HP, MP, level, total and
remaining EXP, growth baselines, base/current stats, and supported equipment; see
[character validation](character-fidelity-validation.md).
Learned techs, TP, and magic access transfer together when confirmed and all
loadouts are representable, and only when the source and template already grant
the same magic access. Spekkio grants magic together with the story counter,
which stays with the template, so a source on the other side of Spekkio keeps the
template's whole tech unit and reports each skipped field as a loss
([probe](../research/magic-access-default-risk.md)). The only exception is a
story-crossing return across the grant ([stage 3a](#stage-3a-spekkios-grant-at-the-end-of-time)),
which moves the counter with it. When SNES → DS conversion transfers them, it also
owns the DS Extras (Dojo) tech-list registry (slot `0x20BB`, 15 bytes). It writes
the template's bits OR the bits the game derives from the tech masks it already
owns and the output's joined mask, and never clears a bit. Every DS profile that
owns `characters` does this: `default`, `safe_v2`, `source_inventory` and the
Cathedral, rescue, cat/candy, Silver Points, household, story-history and
story-crossing experimental profiles. `safe_v1` and plans that preserve template techs leave
the registry alone. Under the default profiles, story/location progression comes from the template;
default forward inventory merging also retains template-only items. The opt-in
source inventory policy below removes ordinary items absent from the source.

The selected DS destination slot must have a valid checksum. Non-target empty
or invalid DS slots stay byte-identical; the writer does not repair them. The
SNES destination writer requires valid checksums in **all three template slots**
even though it patches only one. An unused invalid SNES slot can therefore block
reverse output; use a template with valid normal saves in every slot.
`template_band_validation` is parser/classification evidence, not proof of
battling, event advancement, or an in-game save/reload round trip.

## Output file protection

Save outputs and reports must use distinct paths from their inputs and from
each other. The CLI rejects existing hard-link aliases and conservatively treats
case-only or Unicode-normalization differences as the same path, including when
neither output exists. This naming restriction also applies on case-sensitive
filesystems.

Conversion and batch report writes are staged beside their destinations. Handled
write failures and interruptions restore previous files; if recovery fails,
backup files are retained for recovery. This does not make a multi-file commit
atomic across a process kill or power loss. Batch reports protect every manifest
fixture and eligible catalog template, including fixtures that produce no SNES
planning entry. Reverse reports also protect their decisions file. Offline
transport validation rejects reports that alias its manifest or input saves.
Sidecar paths below join the same alias check and staged commit.

### Recover after an interrupted write

A power loss can leave the save, report and sidecar from different attempts.
An existing output alone does not prove that the conversion finished.

1. Copy the original inputs, template, output, report, sidecar and any hidden
   backup files into a separate recovery directory before another conversion
   or emulator save overwrites them.
2. A handled rollback failure prints the paths it could not restore. Backups
   use `.<destination name>.<random suffix>.bak` beside each destination, for
   example `.result.sav.<random suffix>.bak`. A backup may contain the previous
   destination; identify it using your retained hashes or original copies.
   Do not assume the newest backup is the right save or rename an unidentified
   file over your only copy.
3. Prefer rerunning from the preserved source and template with new output,
   report and sidecar names. Preview the same slots and profile first. If you
   restore a known previous result instead, restore its matching report and
   sidecar together; a sidecar from the interrupted attempt may describe a
   different exported save.
4. Review the source/template paths and slots, losses and sidecar binding in
   the new report. Load the selected slot in the destination game, make a normal
   save and reload it before continuing play.

Handled write/rollback failures have automated checks. A separate
[process-kill qualification](../../data/process_kill_recovery_qualification.json)
interrupts synthetic conversions with SIGKILL after nine completed file-replacement
boundaries on macOS. Existing artifacts remain recoverable by hash, and rerunning
the preserved inputs into fresh filenames reproduces the output, sidecar and
report. A portable abrupt-exit regression also passes against the installed
wheel. Interrupted destinations can be absent or incomplete, so the files must
still be checked together. Filesystem power-loss durability, interruption inside
a rename and concurrent writers remain unverified. The converter does not restore
unsaved emulator memory; resume from a preserved normal save.

## Restoration sidecars

`snes-to-ds`, `auto-snes-to-ds` and `ds-to-snes` keep values the destination
cannot hold, so the return trip can put them back. Restorable values are
character and Epoch names (unrepresentable names, and DS full-width text narrowed
for SNES), plus DS gold, save count and time above the SNES limits. DS-only items,
sub-second SNES time and other reported losses are not restorable.

- A real write with such values also writes `<--out name>.saveconv.sidecar.json`,
  e.g. `result.srm.saveconv.sidecar.json`
  ([schema](../../schemas/conversion-sidecar.schema.json)). If that file already
  exists, it is always replaced, even with an empty sidecar, so it cannot describe
  an older output. Dry runs write no sidecar. Sidecars are written as schema
  version 2, which adds the [story baseline](#story-transport-report-stage-0);
  version 1 sidecars still load and restore unchanged.
- A return trip reads `--sidecar-in PATH`, or else
  `<source name>.saveconv.sidecar.json` when present. A `.dsv` export's sidecar
  describes the raw save inside it; pass it with `--sidecar-in` when the
  reverse command reads extracted raw bytes under another name.
- The sidecar binds only when it names the same game, the source platform as
  its export target, the destination platform as its export source, and the
  source slot as its exported slot. Its `lineage` records play time, save count
  and each character's total EXP from the exported slot; the source must hold
  every one at or above those values, because play only raises them. A lower
  value means the file beside the source belongs to an older or different save.
- Each entry is restored only when the returning save still holds exactly the
  exported value and the return plan already writes that field. If the player
  changed the field, the played value wins. Profiles that do not write a field,
  such as time under `safe_v1`, leave it unrestored. A restored field is not
  captured again, so the next sidecar describes what was actually written.

Lineage is a plausibility check, not proof: a different save that has since
passed every recorded marker could still bind, and would then restore only
fields whose values still equal the exported ones. Keep sidecars with their saves.

| `--sidecar` | Behavior |
|---|---|
| `auto` (default except `strict`) | Write and read as above. A discovered sidecar that is unreadable or does not bind is ignored and reported; a bad `--sidecar-in` is an error. |
| `required` (`strict` default) | As `auto`, but an unreadable discovered sidecar is an error, and so is any loss no capture covers. A readable discovered sidecar that does not bind is still ignored. |
| `off` | Neither read nor write; rejects `--sidecar-in`. A write is refused only when an existing sidecar beside `--out` would bind to the new output; any other existing file there stays untouched. |

The report `sidecar` object lists `captures`, per-field `restorations`
(`restored`, `played_value_kept`, `not_written`, `unrepresentable`,
`unsupported_field`), the considered `input` and the written `output_path`.
`sidecar_recommendation` appears only when the plan has captures, and names the
`entries` a real write would store. Keep original saves; a sidecar recovers only
these fields.

## Story transport report (stage 0)

Every `snes-to-ds`, `auto-snes-to-ds` and `ds-to-snes` report, dry runs
included, has a `story` object. It is stage 0 of the
[story-transport design](../research/story-transport-design.md#stages): checks
are computed and printed, and **nothing is written**. `writes` is
`none (stage 0)`, the plan gains no write, and output saves are byte-identical to
a run without the section. Story, keys, roster and location still come from the
template. Under the [story-history profiles](#experimental-story-history-stage-1a)
`stage` is `1a` and `writes` lists the event bytes that planner wrote. Under the
[story-crossing profiles](#experimental-story-crossing-stages-2a-and-2b) `stage` names the
window, `3b` (reports of earlier versions named the 2300 A.D. window `2a` or
`2b`, the End of Time save point `3a`, the world saves from Medina on `2c` or
`2d`, and the window from the End of Time to Zombor `2e`; `3b` also when the
saves resolve to no window, a hop the planner rejects), and `writes` also lists
the key, location and DS world-copy writes, on a return between the End of
Time save point and the world map the latch `0x1CF` and the DS mode bytes (and
on the arrive hop `0x2138`), and on Robo's join or the arrive hop the roster
(plus, on the join, the joined-mask and DS join-byte writes). Each entry
has `field`, slot `offset`, event `index` (`null` for non-story-history writes), and the
`template` and `written` values. The checks below are unchanged.

- `world_save`: the per-platform world-save test for source and template. It
  requires a primary map in `0x1F0..0x1FF` and events `0x1CF`, `0x1ED` and
  `0x197` at 0; DS also needs `0x204A=5`, `0x2050=0`, `0x2129` equal to `0x00`
  or `0x01` (the values observed at world saves; field saves set bit 7) and
  `0x2052..0x2055` equal to the primary X×8, Y×8. `problems` names each failed
  condition. Under the story-crossing profiles a save of a field window (stage
  3a) takes its save-point test here instead, as the planner does; the section
  keeps its `world_save` name for compatibility. The join and the delta's
  record check apply the same test, and the join compares two saves on one save
  point without their facing.
- `join`: whether source and template are story-equivalent (first hop). The
  `verdict` follows the design. The two saves must have equal events outside
  *admitted* history and pickup entries. They also need equal roster, joined
  mask, keys and primary tuple, and both must pass the world-save test. The
  template must hold no pickup bit the source lacks. A differing history byte that
  is only nominated therefore makes the pair `not_equivalent` at stage 0.
  `equivalent_modulo_nominated_history` repeats the check with nominated history
  set aside. It is informational only and never authorizes a write. `history`
  lists the differing history bytes a join would carry, each with its admission
  verdict.
- `delta`: computed when a bound sidecar carries a story ancestor
  (`governing_check: delta`).
  - `fork_check` compares the template's settled-slot hash with the recorded
    origin.
  - `story_counter` checks that event `0x000` did not fall.
  - `events` lists each index that differs from the ancestor, with its bits and
    admission verdict.
  - `fields_changed` names roster, keys or location fields that moved.
  - `verdict` is `no_change`, `admissible` or `rejected`, with `reasons`. As
    `verdict_rule` states, it applies the design's general return rule under the
    packaged admission table and no profile or stage scope. Under table version 10
    a stage-2a to 3b change (counter, Arris Dome, Proto Dome, Factory, End of
    Time arrival, Truce Canyon pillar, Jerky chain, Zenan Bridge, Heckran Cave,
    vortex, Spekkio or Medina arrival bits) can read `admissible` even when the
    active profile or the hop's band rejects it. On a story-crossing profile,
    `events` leaves out the save-point latch `0x1CF` of a return between the End
    of Time save point and the world map, which the location writer, not the
    event delta, clears or sets. The
    plan's `story_history` issues are authoritative for what is written.
  - `stage_1_scope` flags what the narrower stage 1 would forbid: a changed
    counter, roster, joined mask, keys or primary map, and non-history events.
    `within_scope` is true when none applies.

  Without an ancestor, `status` is `no_ancestor`. A sidecar story that is
  missing, malformed or undecodable gives `unreadable` and `rejected`; field
  restoration from that sidecar still proceeds.
- A bag the decoder cannot fully read leaves the key multiset unknown, so the
  join and delta report `keys are unknown` instead of comparing keys. This
  covers DS-only, duplicate or out-of-range items.

Admission verdicts come from the
[admission table](../../src/saveconv/data/story_admission_table.json): `admitted`,
`nominated` (census or static evidence only), `value_not_observed`, `held` (the
inferred prison bytes `0x190`, `0x191`, `0x199`), `scene` (never written) or
`unlisted`. Table version 10 has one pickup entry per chest record. It admits the
stage 1a bits (chests 9, 24, 28, 30, 109, 110, 111, 208, 235 and 246 and the
Truce Inn flags `0x144&04/08/10/20`), chest 119 (change S1 of the stage 2b
plan), the stage
2a entries `0x0A4&01`, `0x0A4&20`, `0x0A4&40` and
`0x0EC&01/20/40`, the stage 2b entries `0x148&0F`, `0x150&03`, `0x154&0F`
(values) and `0x150&04`, `0x150&08` (bitfields), the stage 2c bitfields
`0x0A6&01`, `0x0A9&1E`, `0x19A&01` and `0x19A&06`, the stage 2d story bitfields
`0x19A&40` (Melchior's hut), `0x1A3&02` (Heckran Cave entered),
`0x1AE&01/02/04/10/20/80` (Heckran Cave ambushes) and `0x1F0&01` (the vortex
after Heckran), which only the later band of the 3b window writes, the stage 3a entries
`0x0E1&02` (Spekkio's grant done, a story bitfield) and `0x1E0&7F` (magic
access, a story value observed at `00` and `47`, which only the tech plan
writes), the stage 2e story bitfields `0x199&80`, `0x19C&20` and `0x1A2&01`
(the Medina arrival), the stage 3b Factory and End of Time arrival entries
`0x058&05` (a story value: Factory entered `04`, Robo's console `01`),
`0x05C&20` (the B1 hatch), `0x0A8&40` (Gaspar's first talk) and `0x1D0&01/02`
(the password and the Power Core), and the story counter `0x000` as a value
entry observed at `0x33`, `0x34`, `0x37`, `0x3C`, `0x4C`, `0x4D`, `0x4E`,
`0x51`, `0x57` and `0x5A`. `0x0A4&04` and `0x0EC&04` are held; chest 31
(`0x004&80`), the Factory Crane Room console `0x058&20`, the inn tuple
`0x166..0x16C` and the two ambush bits no native save holds, `0x1AE&08` and
`0x1AE&40`, and Robo's Spekkio talk `0x0E2&01` stay nominated, as do the Factory
chests, which only the [stage 3b arrive hop](#stage-3b-from-robos-join-to-the-end-of-time)
carries (change S3). The Factory
map-init toggles `0x058&18` and Crane Room toggles `0x05C&0F` are scene bytes,
never written, and a crane code `0x058&40` is unlisted. Events `0x1EC` (last battle lost) and `0x1EE`
(battle-result scratch) are not part of the story record: they are read as 0,
never compared and never written. Since change S2
([stage 2d plan](../research/story-stage2d-plan.md#event-0x14c-the-proto-dome-portal-counter))
the same holds for `0x14C`, the Proto Dome Portal touch counter: the template
keeps its own count, which only changes how many more touches its one-time
Power Tab needs.
Under default profiles the verdicts only describe what the story profiles would
accept; the `delta` verdict applies no stage scope, so an Arris Dome change now
reads `admissible` there.

Default profiles still write a sidecar only when the conversion captures
restorable values or replaces an older sidecar. Story-history profiles always
write one on a real write. Its version 2 `story` object holds the output's story
record (the ancestor), the source's full record (the origin), the origin's
settled-slot hash and the writing `profile_id`. The hash covers the whole slot
except save count and timer, plus SNES `0x5AD` and the DS in-slot checksum, timer
mirror and battle RNG index `0xD57`.

Known limitation for default profiles: ancestor sidecars are not emitted on every
write. A conversion with no restorable captures writes no sidecar, so it leaves no
ancestor. Its return trip then reports only the join, and the delta stays
`no_ancestor`.

## Report shape

`--json-report` writes the machine-readable conversion report described by:

- [conversion-report.schema.json](../../schemas/conversion-report.schema.json)

High-value fields:

- `status`: `ok`, `warning`, or `error`
- `meta`: source/target format, target profile, source slot, target slot. Report
  slots are zero-based, so CLI slot `1` appears as `0`.
- `outcome_summary`: concise grouped summary of what transferred, what stayed preserved, what remains blocked, and the current continuation posture
- `sidecar_recommendation`: whether the plan recommends a lossy sidecar, which filename suffix it expects, and which payload sections would be needed
- `sidecar`, `sidecar_written`: restorable values captured, restorations applied, and sidecar files read or written; see [restoration sidecars](#restoration-sidecars)
- `story`: report-only story checks (world-save test, join, delta and admission verdicts); see [story transport report](#story-transport-report-stage-0)
- diagnostics: detailed field-path and planner output for exact ownership, preserved template details, and blocked reasons
- `issues`, `assumptions`, `losses`, `warnings`: why the run was not exact
- `byte_diff_summary`: changed ranges for the emitted artifact
- `template_compatibility`: progression-band-aware scoring of the selected DS
  template against the SNES source

For default forward migration runs, pay special attention to:

- `meta.target_profile`: usually `chrono_trigger.ds.default`
- `outcome_summary`: the first thing an operator or UI should read
- `outcome_summary.resolution_status`: `resolved` or `needs_decision`
- `outcome_summary.preservation_posture`: why preserved fields stayed on the
  target template:
  `source_absent`, `unresolved_mapping`, `archive_exhausted`, or
  `blocked_on_new_evidence`
- `issues`: preserve-target cases such as DS-exclusive template items
- `losses`: clamped counts, unmapped SNES IDs, and capacity overflow
- diagnostics only when needed: `mapped_fields`, `preserved_target_features`, and `blocked_field_groups`

For progression-aware runs, also pay attention to:

- `outcome_summary.continuation_status`: `trusted`, `risky`, `blocked`, or `unknown`
- `outcome_summary.resolution_status`: whether the plan is executable yet or still waiting on unresolved decision requests
- `template_compatibility.classification`: `compatible`, `risky`,
  `incompatible`, or `unknown`
- `template_compatibility.source_band` and `target_band`: the current coarse
  progression buckets inferred from trusted map/position anchors, with map
  `502` treated only as supporting evidence
- `template_compatibility.reasons`: why the template was considered safe or risky

This scoring is conservative and template-oriented. It does not mean
the converter owns DS story/event writes; it means the chosen template looks
more or less believable as a preserved progression anchor.

Any non-`compatible` template verdict raises report severity to at least
`warning`, even when the owned write plan itself is otherwise clean.

Treat `outcome_summary` as the operator-facing surface. The lower-level arrays
like `mapped_fields`, `preserved_target_features`, and
`blocked_field_groups` remain in the report so automation and debugging can
inspect exact planner output without forcing users to read raw internals first.

A `trusted` continuation label describes the catalog and parser policy, not a
completed gameplay certification. Post-write `template_band_validation` can be
`matches_template`, `shifted`, or `unknown`. It is `null` on dry runs and reverse
runs. An unknown
band does not imply that DS parsing failed; the decoded map/position may simply
fall outside the supported classification model.

`sidecar_recommendation` does not mean a sidecar was written; `sidecar_written`
and `sidecar.output_path` do. Review reported losses directly. For policy flags and decision bundles, see the
[mismatch policy](mismatch-policy.md).

## Catalog-assisted forward workflow

Auto-selection is useful when the curated DS save files already exist locally.
The repository ships catalog metadata, **not those save payloads**. A fresh clone
can use the manual commands above with the user's own saves. Catalog paths
resolve from the working directory; without the payloads, `auto-snes-to-ds`
exits `2` with a missing-file error. See the
[template catalog](template-catalog.md) for available anchors and their limits.

```sh
uv run ct-convert validate-ds-template-catalog
uv run ct-convert auto-snes-to-ds \
  --snes source.srm --snes-slot 1 \
  --dry-run --json-report auto.report.json
```

After review, replace `--dry-run` with `--out result.sav`. Auto-selection ranks
catalog anchors and reports the selected template, family, party match,
spawn-safety policy and grouped outcome. It rejects an incompatible best choice.
A risky, unknown, supporting-only or conditionally safe choice requires
`--allow-untrusted-template` for a real write; dry-run remains available for
inspection. An override does not establish gameplay safety.

Useful options are `--exclude-supporting-only`, `--output-dsv`, and an explicit
`--target-profile`. `--output-raw` is the default for catalog templates.

## Rank curated DS templates

```sh
uv run ct-convert rank-ds-templates --snes source.srm --snes-slot 1 --top 3
```

Add `--exclude-supporting-only` to hide supporting candidates. The JSON output
contains `source`, normalized `source_party`, inferred `source_band`, and
`ranked_templates`. Each candidate exposes compatibility reasons, policy,
`selection_summary` (`trusted`, `override-only`, `blocked`), a recommended
command, party match, family and spawn profile.

Ranking considers compatibility, party shape, selection role and spawn safety;
within a tied tier it uses tracked family cues and shows distinct families
before additional slots from the same family. The [catalog reference](template-catalog.md)
explains these inputs. They rank preserved progression anchors; they do not
transfer source story state.

## Validate the curated template catalog

Before relying on local curated template files, validate the tracked catalog
metadata against the raw bytes available on this machine:

```bash
uv run ct-convert validate-ds-template-catalog
```

Use `--root <path>` when running outside the repository root, because catalog
template paths are stored relative to the repo. Use
`--exclude-supporting-only` when you only want to check templates that can be
selected without supporting-only entries.

The command prints JSON and returns a non-zero exit code when any catalog entry
is missing, has an invalid checksum, or decodes to a different active party,
map, position, or progression band than the catalog claims. This is the
preflight check for local template provenance before batch migration or
controlled fixture analysis.

## Batch auto-migration dry runs

Use the SNES fixture manifest batch runner when you want to see how the current
auto-selection model behaves across a corpus:

```bash
uv run ct-convert batch-auto-snes-to-ds \
  --manifest local-data/path/to/fixtures.snes.manifest.json \
  --dry-run \
  --out-report batch.auto-snes-to-ds.report.json
```

The command validates the fixture manifest, runs the same curated-template
auto-selection path for each occupied SNES raw slot, and writes one aggregate
JSON report. Each entry records the inferred source band, selected template,
template compatibility, outcome summary, and any per-slot failure. The command
exits `1` when any entry fails, after still writing the report. Template paths
resolve from the working directory unless `--template-root` is given.

Batch mode is intentionally dry-run-only for now. Real output fan-out still
needs an explicit output directory and naming policy before it should write
multiple DS saves.

Summarize one or more batch reports when you want the corpus-level decision
surface instead of per-slot detail:

```bash
uv run ct-convert summarize-batch-auto-snes-to-ds \
  batch.auto-snes-to-ds.report.json
```

The summary groups source bands, selected templates, template families,
compatibility classes, continuation statuses, blocked groups, and risk entries.
Use this output to decide whether the next work is more DS templates, better
SNES banding, compatibility-score changes, or controlled progression fixtures.

## DS wrapper options

Forward output matches the manual DS template format by default. Use
`--output-raw` or `--output-dsv` to override the output format. If input wrapper
detection is ambiguous, use `--template-raw` or `--template-dsv`. A malformed
recognizable `.dsv` is rejected instead of silently treated as raw data.

## Reverse DS → SNES details

See [reverse representability](reverse-representability.md) for the field-by-field
contract. For source-only diagnostics, without choosing a template:

```sh
uv run ct-convert ds-to-snes-report \
  --ds source.sav --ds-slot 1 --json-report reverse-report.json
```

This defaults to the narrower `chrono_trigger.snes.report_v1` profile. It does
not preview the template-dependent writes of `ds-to-snes --dry-run`.

Unrepresentable equipment or EXP preserves the entire destination character.
Tech state transfers as a guarded unit, preserving opaque bits. Active-party
changes under the default profile only reorder the same unique members; other changes preserve the target
and report loss. Default story/location and party availability remain template state.
Inactive roster bytes `0x80..0x86` retain a character identity and are preserved
at their template positions. A departure encoding such as `[00,02,84]` therefore
decodes as Crono and Lucca; reordering them leaves `84` intact. Inactive holes do
not hide later active members. Unknown IDs `0x87..0xFF` or missing/inconsistent
native positions prevent sparse-party reordering. The inactive departure roster
has been observed in normal saves and fresh
reloads on both platforms; see [rescue evidence](rescue-progression-evidence.md).
This does not validate arbitrary party compositions or recruitment checkpoints.

Names that cannot fit the destination encoding preserve that individual template
name and report the lost source text. SNES has five encoded glyphs plus a terminator; DS has ten
Shift_JIS bytes. For example, four SNES ellipsis glyphs expand to twelve periods
and cannot fit the DS field. See [partial round-trip invariants](roundtrip-invariants.md).

The experimental exceptions are described below. Reverse default JSON reports
describe each unsupported field and DS-only loss:

- DS-only/unmapped items are reported as losses.
- Silver Points and Cat Food exist on both platforms. Their target values are
  preserved and reported explicitly because fair and household state do not yet
  have coherent transfer ownership; see the [fair-history audit](fair-history-validation.md).
- Inventory counts clamp to 99 with loss; over-capacity or malformed inventories
  block bag writes. Source key-item differences are reported while template key
  items are retained.

The strict source inventory profiles reject the uncertain inventory cases above
instead of clamping or dropping them; their contract is described below.

## Source-exact ordinary inventory profiles

Use `chrono_trigger.ds.source_inventory` or
`chrono_trigger.snes.source_inventory` when ordinary bag quantities should
exactly follow the source, including an item consumed down to zero. Default
forward conversion still merges with the template; default reverse conversion
retains its existing replacement/preservation policy.

```sh
uv run ct-convert snes-to-ds \
  --snes source.srm --snes-slot 2 \
  --ds-template template.sav --ds-slot 1 \
  --target-profile chrono_trigger.ds.source_inventory \
  --out result.sav --json-report inventory-forward.report.json

uv run ct-convert ds-to-snes \
  --ds source.sav --ds-slot 1 \
  --snes-template template.srm --snes-slot 2 \
  --target-profile chrono_trigger.snes.source_inventory \
  --out result.srm --json-report inventory-reverse.report.json
```

Replace `--out ...` with `--dry-run` to inspect first. Both selected slots must
have valid checksums and clean raw inventories; SNES destination templates also
need valid checksums in their other slots. Unknown/dummy/DS-only IDs,
duplicates, half-empty ID/count pairs, wrong DS categories, counts above 99, or
nonzero DS ordinary fourth bytes prevent output. The strict policy does not
clamp counts or retain uncertain ordinary entries. Key IDs/counts stay at their
template byte positions, DS fourth bytes remain unchanged, and genuine source
key differences are reported. Story/location stays template-owned under these
profiles.

The shared item crosswalk is corrected for all profiles: SNES `BD..CF` are
consumables, while `D0..E7` are DS-key-category items. Petal/Fang/Horn/Feather/Seed
remain with the template keys; Pendant is SNES `D6` → DS `5007`. See the
[inventory contract](inventory-merge-design.md) for the ROM evidence and exact
ownership rules.

## Opt-in Cathedral checkpoint profiles

`chrono_trigger.ds.cathedral_experimental` and
`chrono_trigger.snes.cathedral_experimental` add a narrow checkpoint transition
to the corresponding character/resource write surface and require the strict
ordinary inventory policy above. Default story ownership remains unchanged.

Only recorded US save families are accepted. SNES sources include the recorded
pre-organ, post-organ and `post_organ_return` families. DS sources include the
independently played post-organ church save and the corrected
`post_organ_treasure_return`. The older DS pre-organ and post-organ converted
references lost pickup flags and are now rejected; see
[reference provenance](../../data/checkpoint_reference_provenance.json). The
destination is the original pre-Frog template.
Both selected slots need valid checksums. Fingerprints retain event state,
location, roster, key state, and opaque bytes. Validated ordinary IDs/counts are
normalized. SNES hashes an ordered key projection so normal bag sorting can move
keys without changing checkpoint identity; output key positions remain intact.
DS key-array bytes and every fourth byte stay bound.

Other exclusions cover documented player fields, DS checksum bytes, proven
battle scratch, and the ROM-identified SNES menu/battle RNG byte `0x5AD`.
Secondary locations remain exact: the additional SNES return reference records
its observed secondary X instead of masking it. Changing an arbitrary byte can
still reject a save at the same visible chapter. See the
[checkpoint model](../../data/cathedral_checkpoint_model.json) for exact masks.

The profile writes story counter `0x15`, the recorded organ state at event
`+0xFF` (`0x00` or bit `0x10`), the complete nine-entry roster, joined mask
`0xE8`, three pickup bits (`event04&40`, `event1E&08`, `event1D3&08`), and X/Y
`(25,35)` on the already matching map `0x01F1`. It requires
complete character, equipment, name, tech, and ordinary inventory writes. A failed fingerprint,
missing coupled write, or loss/preservation in those coupled fields produces an
error and prevents output; it does not fall back to a partial conversion.

Preview with explicit templates and one-based slot numbers:

```sh
uv run ct-convert snes-to-ds \
  --snes post-frog.srm --snes-slot 2 \
  --ds-template pre-frog.sav --ds-slot 1 \
  --target-profile chrono_trigger.ds.cathedral_experimental \
  --dry-run --json-report cathedral-forward.report.json

uv run ct-convert ds-to-snes \
  --ds post-frog.sav --ds-slot 1 \
  --snes-template pre-frog.srm --snes-slot 2 \
  --target-profile chrono_trigger.snes.cathedral_experimental \
  --dry-run --json-report cathedral-reverse.report.json
```

Use the actual fingerprint-matching saves; the filenames above are placeholders.
To write an accepted plan, replace `--dry-run` with `--out result.sav` (forward)
or `--out result.srm` (reverse). Inspect errors and preserved state in the report.
The [checkpoint validation](cathedral-checkpoint-validation.md) separates static
scene evidence and observed gameplay. This profile does not support arbitrary
checkpoints, whole event-buffer copying, or general story/location transport.

The recorded profile-driven round trip passed: forward output loaded in DS,
opened the organ, battled, saved, and reloaded; that played DS save then converted
into the original pre-Frog SNES template, retained the open passage without
replaying recruitment or the organ, battled, saved, and freshly reloaded.
That recorded trajectory used no manual save patches or savestates. It validates
that bounded checkpoint, not an indefinitely repeatable playthrough. Consult the
linked validation record for the separately observed scope of later inventory
policy changes.
The September 26 castle-chest correction passed DS empty-chest interactions and
a game-written DS return to SNES with battle/save/fresh reload. A subsequent
audit also identified the Guardia Forest Power Tab/Strength Capsule flag. Its
source state now accompanies the bag and character stats. Its DS immediate
save/fresh reload and tested no-award forest interactions pass; the game-written DS return also passed SNES battle/save/fresh reload.

## Experimental rescue checkpoint

`chrono_trigger.ds.rescue_experimental` and
`chrono_trigger.snes.rescue_experimental` select the separate post-rescue,
post-farewell checkpoint before Marle rejoins. Use the same explicit-template
commands above with the rescue profile and an admitted rescue source. The target
is still the original pre-Frog reference. Earlier Cathedral sources, incomplete
farewell state and later Marle-recovered saves are not interchangeable.

The profile writes counter `1C`, farewell, Hall-latch and puzzle state, three
source pickup bits, the full roster/joined mask, and world-map X/Y `(35,26)`.
Complete coupled player/inventory transfer is required; all fingerprint masks
remain unchanged. Fair/trial history and secondary locations remain target-owned.
See [rescue evidence and acceptance](rescue-progression-evidence.md) for the
recorded successful immediate reload, castle/Marle/battle and Cathedral revisit
checks in both directions, with their exact limitations. These results apply to
the recorded references, not arbitrary post-rescue saves.

## Experimental cat and candy history

The opt-in profiles `chrono_trigger.ds.cat_candy_experimental` and
`chrono_trigger.snes.cat_candy_experimental` exchange cat and candy choices
between four exact reviewed post-Marle save families at world `(35,26)`.
Use the explicit-template commands with the appropriate destination profile;
check the dry-run report before writing. Unknown references reject the entire
conversion, including nearby saves with changed trial, household, key or opaque
state. A matching location or story counter is insufficient.

These profiles transfer source-exact ordinary inventory and complete confirmed
player state, and reject reported losses or missing play-time writes. They own
only the two cat-history bits and the coupled candy complaint/testimony bits.
Other fair choices, Silver Points, Cat Food, keys, story progression and position
remain target-owned. They cannot be combined with checkpoint advancement.
The [validation record](cat-candy-transport-validation.md) identifies exact
references, completed trial/parcel routes and their limits; this is not general fair-history or
whole-campaign transport.

## Experimental Silver Points

Use `chrono_trigger.ds.silver_points_experimental` or
`chrono_trigger.snes.silver_points_experimental` with an explicit template to
exchange the fair balance between the reviewed story `08`, world `1F0` save
families. Inspect `--dry-run` first. A matching chapter and position alone is
insufficient: unknown retained state rejects output.

The profile accepts balances from 0 through 200, requires matching household
state and complete loss-free player transfer, and adds only the Silver Points
byte to the source-exact inventory profile. The report shows source and template
trial-history bytes `54/55`; the template's choices remain in the output.
Cat Food, cat population, prizes, keys, story and location also remain with the
template. This profile cannot be combined with cat/candy or checkpoint writes.

The [currency validation record](silver-points-transport-validation.md) identifies
accepted references and actual save/reload and spending checks. Arbitrary fair
saves, suspended scenes and later campaign states remain outside this contract.

## Experimental household

`chrono_trigger.ds.household_experimental` and
`chrono_trigger.snes.household_experimental` are experimental. Converted
households from the recorded families are accepted in play, within the limits in
the [household validation](household-transport-validation.md). With an explicit template they copy the source's cat
count, prize/won-cat flags, clone flags and Cat Food (events `53/5D/5E/5F`) as
one unit, on top of the source-exact inventory profile. Only the recorded
native fair saves listed in `data/household_transport_model.json` are admitted as
source or template; other saves are rejected. Inspect `--dry-run`
first; its warnings show the source and template household values.

The whole conversion is rejected, with the reason in the report, for
out-of-range household values, prize or clone flags for characters the template
has not recruited, a won cat with fewer than two joined template characters, the
Clone revival route (`7C&01`, `14F&01` or the Clone key) in either save, a template
saved inside the fair, or an incomplete player-state transfer. It cannot be
combined with checkpoint, cat/candy or Silver Points profiles; Silver Points and
story stay with the template. See the
[mapping matrix](../overview/mapping-matrix.md#experimental-household).

## Experimental story history (stage 1a)

`chrono_trigger.ds.story_history_experimental` and
`chrono_trigger.snes.story_history_experimental` are experimental. The stage 1a
gameplay gate passed in both directions
([validation](story-history-validation.md)): chests 28, 109, 110 and 111 and
the `0x144` bits were played; the other admitted chests are unplayed.
They are the source-exact inventory profiles plus `story_history`, and are
offered by `snes-to-ds` and `ds-to-snes` with an explicit template, not by
`auto-snes-to-ds`. The only story bits they can write are the admitted chest bits
(chests 9, 24, 28, 30, 109, 110, 111, 119, 208, 235 and 246) and the Truce Inn
(600 A.D.) NPC flags `0x144&04/08/10/20`. Counter, roster, joined mask, keys,
location, inn, fair, tally and every other event stay with the template.

A switch is two conversions with the same pair of saves:

1. **First hop (anchor).** No story sidecar is located, so nothing story-related
   is written. Source and template must be story-equivalent apart from nominated
   history: equal roster, joined mask, keys and primary location tuple, both
   world saves, and no other event difference. They must also be byte-equal on
   every pickup byte (`0x001..0x020`, `0x1D3`) and on the admitted `0x144` bits.
   The plan warns `no story sidecar: treated as a first hop`. The write always
   emits `<--out name>.saveconv.sidecar.json` with the story ancestor and the
   profile ID.
2. **Return (delta).** Play on the other platform, make a world save, then convert
   back with the other story-history profile onto the **same original save** as
   template, with the sidecar beside the source or passed by `--sidecar-in`. The
   bits the source set since the ancestor are OR-ed into the template; nothing is
   cleared or copied as a whole byte. The location stays where the template was
   saved.

The whole conversion is rejected, with every reason in the report and CLI error,
when:

- the profile also owns checkpoint, cat/candy, Silver Points or household
  transfer, or the ordinary player-state transfer is incomplete or lossy (for
  example DS play time above the SNES limit);
- either save fails the world-save test (a save-point or field save) or has an
  unreadable key bag;
- on a first hop, the pair is not story-equivalent, or differs in any pickup
  byte or admitted flag in either direction;
- on a return, the sidecar story is unreadable, was not written by a
  story-history hop (another profile, or an older sidecar without `profile_id`),
  or describes another platform; the template differs from the recorded origin
  (a fork: any grinding, shopping or story change on the original save, or another
  save); the source changed the counter, roster, joined mask, keys, primary map
  or any story event; the template disagrees with the ancestor on a pickup byte or
  admitted flag; any changed bit is not admitted (an inn rest, a fair choice, a
  `0x1D3` pickup or any other chest); an admitted bit was cleared; or the
  ancestor's key bag is unreadable.

One case only warns, because it uses another profile and must not change that
profile's output: a return with a default or `source_inventory` profile whose
bound sidecar came from a story-history hop, when source and template differ in a
pickup byte or admitted flag. The plan gets a `story_history` warning naming the
bits; no story byte is written. Return with the matching story profile instead.

Sidecar rules for these profiles: `--sidecar off` is refused, and a located
sidecar that does not bind (another game, platform, slot or an earlier lineage)
or has no story record is an error instead of being ignored. Dry runs write no
sidecar.

User-facing risks:

- **Lost sidecar.** A save that comes back without its sidecar is treated as a
  first hop. If the player opened an admitted chest or set a Truce Inn flag on the
  other platform, the pickup check rejects the conversion and asks for the
  sidecar. If the player changed only non-admitted history, such as an inn rest or
  a fair choice, that history is silently replaced by the template's; the
  first-hop warning is the only signal. Keep each sidecar beside its save.
- **Wrong return profile.** Returning from a story-history hop with a default
  or `source_inventory` profile carries the chest's item in the bag but leaves
  the chest closed in the template, so it can award the item again. Only a
  warning reports this; return with the matching story profile.
- **Narrow returns.** Any return with an inn rest, a non-admitted chest, a
  `0x1D3` pickup or a story step is rejected.
- **Unverified writers.** Two SNES graphics stores (`C303F2`, `C304D3`) were not
  resolved statically; stage 1a limits exposure to the ten admitted chests.
- **DS-only state.** Minimap, bestiary and DS locals stay stale, as with every
  profile.

See the [mapping matrix](../overview/mapping-matrix.md#experimental-story-history)
and the [stage 1a evidence](../../data/story_stage1_admission_evidence.json).

## Experimental story crossing (stages 2a and 2b)

`chrono_trigger.ds.story_crossing_experimental` and
`chrono_trigger.snes.story_crossing_experimental` are experimental. The stage 2a
gameplay gate passed in both directions
([validation](story-crossing-validation.md)); stage 2b,
[Robo's join](#stage-2b-robos-join), passed its gate in both directions
([validation](story-crossing-2b-validation.md)). They are the story-history profiles plus the `story_crossing` field
group, so the [stage 1a](#experimental-story-history-stage-1a) sidecar rules,
command availability and first-hop behavior apply unchanged. The stage 1a
profiles keep their exact ownership.

They move story steps across platforms inside one window, labelled 3b
([plan](../research/story-stage3b-plan.md)). It has two bands joined by one hop:
the 2300 A.D. band (formerly the 2b window) from the Bike Key boundary
([plan](../research/story-stage2-plan.md#2-stage-2a-implementation-plan)) through
[Robo's join](#stage-2b-robos-join); the band from the End of Time to Zombor
(formerly the 2e window), which holds
[Spekkio's grant](#stage-3a-spekkios-grant-at-the-end-of-time) at the End of Time
save point (formerly 3a), [Medina to Zombor](#stage-2d-window-medina-to-zombor)
(formerly 2d) and the [return from the save point to the 1000 A.D.
world](#stage-2e-from-the-end-of-time-to-medina); and the
[arrive hop](#stage-3b-from-robos-join-to-the-end-of-time) from a 2300 A.D. world
save at `0x3C` to the End of Time save point at `0x4C`. Each save of a hop must
be a window save: a 2300 A.D. world save, a save on the End of Time save point at
`0x4C` or `0x4D`, or a world save from `0x4E` on. A hop that ends in 2300 A.D.
may change only that band's story bits, a hop that starts at the End of Time
only the later band's; only the arrive hop crosses the gap. In the 2300 A.D.
band a return writes, from the source:

- the story counter `0x000`, only as `0x33`, `0x34`, `0x37` or `0x3C`;
- the admitted Arris Dome bits `0x0A4&01/20/40` and rat password `0x0EC&01/20/40`,
  plus the stage 1a chests (109–111, 119 and 208 are the ones in this window);
- the Bike Key gain: DS `0x5006` in the next empty key entry, or SNES `0xD5` at
  the lowest bag index the ordinary inventory leaves empty;
- the primary, secondary and tertiary location tuples, and on DS the world
  copies `0x2052..0x2055` (primary X×8, Y×8). Only the primary tuple is
  validated (map `0x1F2`; on the template, equal to the ancestor's). The
  secondary and tertiary tuples hold the last field (`0x0D6`, Arris Dome, at
  native window saves) and are copied unchecked.

Event bytes are merged as `(template & ~c) | (source & c)`, with `c` the bits
the source changed since the ancestor; a console toggled back therefore
travels, while a cleared chest or rat-password bit still rejects. The roster
and joined mask are written only on Robo's join.

Every guard of stage 1a applies, with the stage 1a scope replaced. The whole
conversion is also rejected when:

- **window:** the ancestor, source or template counter and primary map do not
  form a window pair (`0x33`, `0x34`, `0x37` or `0x3C` on `0x1F2`, the 2300 A.D.
  world map, or a pair of the later band; `outside the story-crossing windows:
  …`), or the counter fell. First hops are checked too, so the profiles refuse
  saves outside the window. Reports of earlier versions also named a hop that
  mixed the two former windows (`crosses story-crossing windows: …`); since 3b
  the bands' own checks and the [3b bans](#stage-3b-from-robos-join-to-the-end-of-time)
  refuse it instead;
- **DS-only bytes:** on the DS save of the hop, `0x2129..0x2178` is not the
  window value at its counter (`0x2138 = 06` in 2300 A.D., `07` from the End of
  Time arrival on; `0x2166 = 07`, all else 0) or `0x43A`/`0x43B` is not 0;
- **scope:** the roster or joined mask moved outside Robo's join, or a changed
  event bit lies outside the 2300 A.D. band's story bits (`0x000`, `0x0A4`,
  `0x0EC`, `0x148`, `0x150`, `0x154`) and the admitted chest and Truce Inn entries
  (`not supported in the 3b window: …`). A change the table only nominates, such
  as an inn rest, is refused as `not supported in the 3b window: …` with the
  fallback: convert a world save made before it, or use a default profile;
- **template:** the template differs from the ancestor on a changed event bit,
  in its keys, or in its primary location;
- **magic access:** event `0x1E0` differs between ancestor, source and
  template, or the tech plan would write another value there. A difference
  between the source and the template is also named, on first hops too, as
  `magic access differs: source 0x4D (Crono, Lucca, Robo), template 0x47
  (Crono, Marle, Lucca); the parties met Spekkio differently or a leg revisited
  him`, with the fallback of a default profile, which keeps the target's techs;
- **keys:** the source keys are not the ancestor's plus at most one Bike Key
  (count 1), or the template has no free position for it. A DS key list that is
  full or has an empty entry before a used one is refused, because the game's
  handling of such a hole is unverified;
- **two-way rule:** on the source, the template, the ancestor or the planned
  output, the Bike Key is held without counter `0x37` or the reverse, or the
  Seed or the Jerky is held;
- **pinned bits:** on the same saves, the Factory and End of Time bits
  (`0x058&05`, `0x05C&20`, `0x0A8&40`, `0x1D0&03`), every story bit of the later
  band, the scene toggles `0x058&18` and `0x05C&0F` and magic access
  (`0x1E0&7F`, `0x0E1&02`) are clear (`story bits and counter disagree: …`,
  `magic access and story counter disagree: …`); a Factory bit names the
  Factory ban.

Loss stripping is exact. The ordinary player guard still rejects every loss
except the one the Bike Key write replaces: `key_item[0x5006]` (DS source) or
`key_item[0xD5]` (SNES source), count 1 lost, on a return whose key gain passed.
A first hop strips nothing, so an anchor whose saves differ in the Bike Key
rejects.

User-facing risks, beyond those of stage 1a:

- **Location with stale DS locals.** The party is moved, but DS saved locals,
  minimap and music stay with the template. No converted play has done this
  yet; it is the assumption most likely to be wrong.
- **SNES key position.** The Bike Key lands after the packed ordinary items, not
  in the hole the native game used; the game looks keys up by ID.
- **Narrow window.** A closed-again console, a `0x0EC&10` memo state, the Seed
  counters `0x35`/`0x36`, the [2b route bans](#stage-2b-robos-join) and any save
  outside the window are rejected.
- **Music.** The template song byte stays and may play the wrong track until
  the next map change (unverified).
- **Static evidence.** Producers come from a decoder with undecoded spans that
  were raw-scanned only.

See the [mapping matrix](../overview/mapping-matrix.md#experimental-story-crossing)
and the [stage 2 evidence](../../data/story_stage2_admission_evidence.json).

### Stage 2b: Robo's join

The 2300 A.D. window also reaches counter `0x3C`: a world save after Robo
joined at Proto Dome, normally at its exit (114,51)
([plan](../research/story-stage2b-plan.md)). Its gameplay gate passed in both
directions ([validation](story-crossing-2b-validation.md)); changing Robo's
weapon after a converted join is untested.

A return whose ancestor stands at `0x37` and whose source at `0x3C` is a join
hop. It writes, from the source:

- the counter `0x3C`, the Proto Dome bits `0x148&0F` and `0x150` (who stayed
  behind, `0x150&03`: `01` Marle, `02` Lucca; the two battles `0x150&04/08`) and
  the race result `0x154&0F`;
- the roster `canonical.party.roster[0..8]`, copied from the source, and the
  joined mask `F8`;
- on DS output only, Robo's bit `0x08` in the name-entry mask `0xD5A` and the
  Extras unlock byte `0x20AE` (other bits stay as in the template), and the DS
  Extras tech list re-derived with Robo joined;
- the location, as in the rest of the window.

Robo's record travels with the ordinary character writes; the join itself does
not change it. The membership loss the ordinary party plan reports for Robo in
and the stay-behind member out is the only loss a join removes, and only when
its values are exactly the source's and template's active members. SNES has no
other join bytes.

Join rules (each refused conversion names its rule):

- **one boundary per conversion:** from `0x33` or `0x34` straight to `0x3C`
  (the Bike Key and the join in one conversion) is refused. Convert a world
  save at `0x37` first, then the join;
- **recorded rosters only:** every save of the hop, and the output, must hold a
  roster the games were seen to write. Before the join the active party is
  Crono, Marle and Lucca in any order, with reserve `81 82 80 80 80 80`. After
  it the active party is Crono, Robo and the member who came along, in any
  order, with reserve `82 01` or `01 82` (Marle stayed) or `02 81` (Lucca
  stayed), then `80`s (`roster is not a recorded layout for …`). Both platforms
  were recorded with both choices;
- **consistent party bytes:** the joined mask is `E8` before `0x3C` and `F8` at
  it, and `0x150&03` names Marle or Lucca exactly at `0x3C`
  (`joined mask and story counter disagree: …`,
  `party choice and story counter disagree: …`);
- **template party:** the template's roster and joined mask equal the ancestor's
  (`template party differs from the ancestor`);
- **party plan:** the ordinary party plan kept the template party for any
  other reason than the membership change, such as an unconfirmed source party
  (`party plan preserved the target: …`); the reverse planner blocks such a
  party, and the player guard refuses that.

Not supported in the 2300 A.D. band of the 3b window (the conversion is refused):

- a Proto Dome swap, or any other reserve or joined-mask change, between two
  saves at `0x3C` once a join was carried (`a party change between two saves at
  counter 0x3C`). A join whose source swapped before saving is supported: the
  swapped roster is a recorded layout and travels as it is;
- meeting Johnny without racing, or winning the race
  (`Johnny's race was won or not run (0x154)`);
- a 2300 A.D. world save made after entering the Factory (`entering the
  Factory (0x058)`); the Factory travels only with the
  [arrive hop](#stage-3b-from-robos-join-to-the-end-of-time);
- the Bike Key and Robo's join in one conversion.

Fallback: convert a world save made before the unsupported action (for the
join, one at `0x37` after the race), or use a default profile, which keeps the
target's story, party and location. A save that went through a checkpoint
profile may lack Frog's bit in `0xD5A`/`0x20AE`; the join adds only Robo's.

### Exact Tata counter return

The story-crossing profiles also admit the exact sidecar-backed ancestor `5A` /
played source `5D` / original template `5A` Tata return, with all primary locations
on world `1F1` and full events `007`/`074` zero. Only counter `000` adds story ownership;
ordinary player state and all three source tuples remain coupled. Unchanged `5D`
anchors/returns, skips, Gauntlet/chest history and later progression are refused.
[Both actual orders](story-tata-transport-validation.md) pass normal saves/fresh
reloads and three reachable consumers. Original `086`, eastern `087`, audible
playback and later history remain unverified. Keep the sidecar from the conversion
that produced the played source; the two recorded orders use distinct sidecars.

### Stage 2d window: Medina to Zombor

The same profiles also carry the Medina-to-Zombor window, now part of the 3b
window (labelled 2d, then 2e, before the merges), between
world saves at counter `0x4E` (1000 A.D. map `0x1F0`, after Medina, before or
after Heckran Cave), `0x51` (`0x1F0`, after Heckran), `0x57` (600 A.D. map
`0x1F1`, at the Zenan Bridge after the Jerky) and `0x5A` (`0x1F1`, after Zombor)
([2c plan](../research/story-stage2c-plan.md#2-implementation-plan),
[2d plan](../research/story-stage2d-plan.md#4-stage-2d-plan)). It is the stage
2c window, Heckran to Zombor, extended down to `0x4E`; reports of earlier
versions named it `2c` or `2d`. A return writes the counter, the Heckran Cave entry
`0x1A3&02`, the vortex `0x1F0&01`, the Truce Canyon pillar bit `0x0A6&01`, the
Jerky chain `0x0A9&1E`, the Zenan Bridge bits `0x19A&07`, Melchior's hut
`0x19A&40`, the Heckran Cave ambushes `0x1AE` and the location, which moves the
party between eras. Only this window carries the hut and the ambushes; stage 1a
and the 2300 A.D. window refuse them. No key and no magic access moves.
The DS world copies follow the written primary tile on both eras; the warning
names the window and the bans below.

The 2c gate passed for Legs A and C
([validation](story-crossing-2c-validation.md)); a DS-played Zenan-to-Zombor
step is unplayed. The `0x4E` extension passed its gameplay gate
([validation](story-crossing-2d-validation.md)); a DS world save on the vortex
arrival tile fails the world-save test, so convert one made a step away.

Not supported in this window (the conversion is refused):

- reaching 1000 A.D. through the Bangor Dome gate instead of the Medina pillar
  (`not supported in the 3b window: 1000 A.D. was reached through the Bangor
  Dome gate (0x0A6&02)`);
- entering Medina without the End of Time pillar (`… Medina was entered without
  the End of Time pillar (0x199&80)`, after the counter disagreement);
- declining the vortex after Heckran (`… the vortex after Heckran was declined
  (0x1F0&01)`, after the counter disagreement), until a declined vortex is
  recorded;
- a Heckran Cave ambush no native save holds, `0x1AE&08` or `0x1AE&40`
  (`… (a Heckran Cave ambush never observed natively)`), until the gate's step 0
  observes them;
- collecting the Proto Dome Power Tab during the leg (`… the Proto Dome Power
  Tab (0x14A&01)`);
- a source and template that met Spekkio differently, or a leg that revisited
  him (`magic access differs: …`);
- leaving the Zenan Bridge captain without taking the Gold Helm
  (`… the Gold Helm was not taken (0x19A&01)`);
- resting at an inn during the played leg (`… an inn rest (0x166)`);
- opening the Guardia Kitchen chest (chest 31, `… chest 31 (0x004&80)`);
- a world save at counter `0x4D` (after Spekkio, before Medina) or `0x54`
  (between the 600 A.D. arrival and the Jerky handover), a `0x4E` save on the
  2300 A.D. map, or holding the Jerky;
- a 2300 A.D. ancestor with a source on these world maps (`… crossing the End of
  Time on the world map in one conversion`). A return from the End of Time save
  point onto these world saves is the
  [2e hop](#stage-2e-from-the-end-of-time-to-medina), with its own bans.

Fallback: convert a world save made before the unsupported action, or use a
default profile, which keeps the target's story, location and techs. A door
entry or a declined vortex leaves no earlier world save in the window, so use a
default profile.

Event `0x14C`, the Proto Dome Portal touch counter, is template-owned since
change S2: saves whose lineages walked the portal corridor a different number of
times join, and the target keeps its own count. Only the Power Tab it awards is
refused, as above.

The 2300 A.D. guards apply per band, with these differences:

- **DS-only bytes:** `0x2138` must be `07`.
- **scope:** a changed story bit must be one of the later band's: `0x000`,
  `0x0A6`, `0x0A9`, `0x0E1`, `0x199`, `0x19A`, `0x19C`, `0x1A2`, `0x1A3`,
  `0x1AE`, `0x1E0` and `0x1F0`, so an Arris Dome change, for example after a
  detour through the Proto Dome pillar, is refused. Unlike chests, the hut and ambush bits must be equal on a
  first hop. Magic access `0x1E0` is a window bit only so that the admission
  table judges it; the tech plan alone writes it, and a world-to-world return
  whose source gained or lost a member's grant still rejects (the player guard,
  `magic access differs`, the table and the tech-plan check).
- **keys:** any key change is refused; nothing is stripped from the losses.
- **pinned story bits:** on the ancestor, source, template and planned output,
  every counter requires the Medina bits `0x199&80`, `0x19C&20` and `0x1A2&01`
  and `0x0A6&02` clear; `0x4E` requires the vortex `0x1F0&01` clear and
  `0x0A6&01`, `0x0A9&1E` and `0x19A&07` at `00`; from `0x51` on the cave entry
  `0x1A3&02` and the vortex are set, and the 2c bits are `00` at `0x51`, `01`,
  `1E` and `01` at `0x57`, and `01`, `1E` and `07` at `0x5A`; and from `0x4C`
  on the Factory bits are set (`0x058&05 = 05`, `0x05C&20`, `0x1D0&03`), so is
  Gaspar's first talk `0x0A8&40`, Proto Dome and the race are final
  (`0x148 = 0F`, `0x150&0F = 0C`, `0x154 = 09`) and the scene toggles
  `0x058&18` and `0x05C&0F` are clear (`story bits and counter disagree: …`).
  Partial bridge states and a partial Jerky chain are refused.
- **magic access:** on the same saves, Crono's grant `0x1E0&41` and `0x0E1&02`
  are set, as Spekkio left them (`magic access and story counter disagree: …`).
- **output pair:** the planned output's counter and the written primary map
  must form a window pair (`planned output counter … is not a pair of the 3b
  window`).

Era-adjacent bytes stay with the target save: the current song, the DS
minimap and area list, DS script locals and battle settings. Expect the world
music to fade to the right track, and the DS minimap to lack areas first
visited on the other platform. See the
[stage 2c evidence](../../data/story_stage2c_admission_evidence.json) and the
[stage 2d evidence](../../data/story_stage2d_admission_evidence.json).

### Stage 3a: Spekkio's grant at the End of Time

The same profiles also carry Spekkio's grant across platforms, now part of the
3b window (labelled 3a, then 2e, before the merges)
([plan](../research/story-stage3-plan.md#3-stage-3a-plan)). Its gameplay gate
passed in both directions ([validation](story-crossing-3a-validation.md)): the
receiving game lists and casts Lightning, Ice and Fire, Spekkio does not repeat
the ceremony, and the DS Dojo lists the new techs. A grant with Robo in the party
was not played.

It covers the hops whose source stands on the save point. Every save of the hop stands on the
End of Time save point (map `0x1D0`, tile (24,22), any facing) at counter `0x4C`
(after Spekkio's first talk, before the grant) or `0x4D` (after the grant, the
fight declined or lost). Its saves take the **save-point test** instead of the
world-save test: the primary on that tile, `0x1CF = 80`, `0x1ED = 00` and
`0x197 = 00`, and on DS `0x204A = 2`, `0x2050 = 0` and `0x2129` `00` or `80`
(`source fails the save-point test: …`). On a first hop the facing is not
compared, because the template keeps its own.

A return from `0x4C` to `0x4D` writes:

- the counter `0x4D` and `0x0E1&02`, as event bytes;
- Spekkio's grant through the tech plan: magic access `0x1E0` (the source's low
  seven bits, the template's bit 7), the tech counts, the single, dual and
  triple masks and the total and next-tech TP, and on DS the Extras tech list.
  Default profiles keep the template's tech unit when magic access differs; this
  return is the one exception. It moves the unit only when the source holds
  exactly the grant to its active party, Crono active and Robo not
  ({Crono, Marle, Lucca} is the grant played so far), and every tech and TP value
  equals the origin's except that grant: each granted member's count goes from at
  most 2 to 3, `E0` joins the single mask, and the next-tech TP becomes 160
  (Marle 150) (`Spekkio's grant must move as one unit: …`).

Nothing else moves: the template keeps its location, every field and scene byte,
the DS mode bytes, world copies and locals, `0x2138` and its keys, roster and
joined mask. DS-only state stays with the template too. A native DS grant also
sets bit `0x20` of the DS music-request history `0x20B6`; a 3a output keeps the
template's value. That is a recorded DS-only loss, not a correctness risk: the
byte is play history ([DS-only state](../research/ds-only-state.md)). A return
between two saves at the same counter carries only chest and Truce Inn history.

Not supported at the End of Time (the conversion is refused):

- Spekkio's grant or his later talk with Robo in the party
  (`not supported in the 3b window: Spekkio's grant or talk with Robo in the
  party (0x1E0&08, 0x0E2&01)`), until such a grant is recorded;
- a won Spekkio fight (`… a won Spekkio fight (0x0E1&FC)`); a lost or declined
  fight is supported;
- on the return that carries the grant, a battle or any other tech or TP change
  since the anchor, including a Spekkio fight that moves TP (`Spekkio's grant
  must move as one unit: techs or TP differ from the origin beyond the grant:
  …`); convert a save made right after the grant;
- a save away from the save point (another tile, map or save point), other
  than the 1000 A.D. world saves of the
  [2e hop](#stage-2e-from-the-end-of-time-to-medina) and the 2300 A.D. world
  saves at `0x3C` of the [arrive hop](#stage-3b-from-robos-join-to-the-end-of-time);
- magic access without the counter or the counter without magic access
  (`magic access and story counter disagree: …`).

Fallback: convert a save made before the unsupported action, or use a default
profile, which keeps the target's story, location and techs.

The guards also pin, on every 3a save and the planned output, Gaspar's first
talk `0x0A8&40`, Proto Dome cleared (`0x150&0F = 0C`) and magic access per
counter (`0x1E0&7F = 00` and `0x0E1&02` clear at `0x4C`; Crono's grant
`0x1E0&41` and `0x0E1&02` set at `0x4D`) and the Medina bits `0x199&80`,
`0x19C&20` and `0x1A2&01` clear. On DS records the script block holds
the window value `0x2138 = 07`, with `0x2129` judged by the save-point test. On
the planned output, each of Crono, Marle, Lucca and Frog has a tech count of 3
or more exactly when the member's magic bit is set, and each granted member's
planned count is 3 and next-tech TP the grant's. See the
[stage 3 evidence](../../data/story_stage3_admission_evidence.json).

### Stage 2e: from the End of Time to Medina

Stage 2e ([plan](../research/story-stage2e-plan.md#3-the-minimal-2e-rule))
merged the End of Time save point and Medina to Zombor into one window,
labelled 2e and since stage 3b part of the 3b window, so that an End of Time
lineage can continue into 1000 A.D. Reports named stage `2e` for every hop of
the merged window (`3b` since), including the former 2d and 3a hops, whose
writes are unchanged. The new hop passed its
gameplay gate in both directions ([validation](story-crossing-2e-validation.md)): the receiving game stands on the
written Medina tile under the 1000 A.D. label, the End of Time leftovers in the DS
template load unchanged and cause nothing visible, and play continues through
Heckran. A one-hop `0x4D` to `0x51` return (Leg G) was not played.

Which save gives the location depends on where the source stands:

- **Source and template on the End of Time save point** (`0x4C`, `0x4D`): the
  template keeps its location and every field byte, as
  [at the End of Time](#stage-3a-spekkios-grant-at-the-end-of-time). A source
  on the save point over a 2300 A.D. template is the
  [arrive hop](#stage-3b-from-robos-join-to-the-end-of-time).
- **Source on a world map** (`0x4E` to `0x5A`): the location comes from the
  source, as [from Medina to Zombor](#stage-2d-window-medina-to-zombor).

The new hop is a return whose ancestor and template stand on the End of Time
save point at `0x4D` and whose source is a 1000 A.D. world save at `0x4E`
(Medina) or `0x51` (after Heckran), in either direction. It writes:

- the counter and the Medina arrival bits `0x199&80`, `0x19C&20` and
  `0x1A2&01` (admission table version 9), plus any other admitted 2e bit the
  leg set, such as Melchior's hut or, at `0x51`, the cave and vortex bits;
- the three location tuples from the source, and on DS the world copies
  `0x2052..0x2055` (primary X×8, Y×8);
- the save-point latch `0x1CF = 00`. The event delta never writes this scene
  byte; the location writer clears it on this hop only, and only when it
  changes from `80` to `00`;
- on DS, the world mode bytes `0x204A = 5`, `0x2050 = 0` and `0x2129 = 00`.

The template keeps its DS locals (the save point's object coordinates and party
IDs), the DS world song `0x2082`, area registry, minimap, music history and
bestiary, the field song (DS `0xD58`, SNES `0x5AE`), the battle cursor and
`0x14C`. No magic access, key, roster or joined mask moves. A last check, L2,
applies the plan's story and location writes to the template and runs the
world-save test on the result (`planned output fails the world-save test: …`).

Not supported in the 3b window (the conversion is refused):

- Spekkio's grant and leaving the End of Time in one conversion, an ancestor
  at `0x4C` with a world source (`not supported in the 3b window: Spekkio's
  grant and leaving the End of Time in one conversion`). Convert a save made on
  the End of Time save point after the grant first;
- leaving the End of Time and reaching 600 A.D. (`0x57`, `0x5A`) in one
  conversion (`… leaving the End of Time and reaching 600 A.D. in one
  conversion`), until a gate leg covers it. Convert a world save made in 1000
  A.D. first;
- a save on the End of Time save point after Medina, at `0x4E` or later
  (`… a save at the End of Time save point after Medina (counter 0x4E or
  later)`), which forms no window pair. Convert a world-map save instead;
- a return from a 1000 A.D. or 600 A.D. world save onto the End of Time save
  point. The only return onto the save point from a world save is the
  [arrive hop](#stage-3b-from-robos-join-to-the-end-of-time) from 2300 A.D.

Fallback: convert the save the ban names, or use a default profile, which keeps
the target's story, location and techs.

Risks: the template's End of Time DS locals, a world song byte of `00` and the
field song `3E` stay in the output, and only step 0's one DS boot has played
them. Native world saves carry residue from the last field map at the same
local indices, and world loads restore saved locals verbatim; step 0 booted
such an output with no visible effect, and the game's own re-save restored the
native values. On every story-crossing SNES-to-DS return that writes the
location (2300 A.D., the arrive hop and the later band alike),
`template_compatibility` scores the source
against the written output and adds the reason `the story crossing wrote the
source's location, replacing the template band (…) with the output band`. On
the new hop this turns `continuation blocked` into `continuation risky`; on the
recorded 2a to 2d returns it adds only that reason, with the classification,
continuation status and output bytes unchanged. A dry run writes no output and
still compares the source with the template. The story report's general-rule
`delta` leaves the latch to the location writer, so it reads `admissible` on
this hop. See the
[stage 2e evidence](../../data/story_stage2e_admission_evidence.json).

### Stage 3b: from Robo's join to the End of Time

Stage 3b ([plan](../research/story-stage3b-plan.md)) merges the 2300 A.D. window
(2b) and the window from the End of Time to Zombor (2e) into one window,
labelled 3b, and adds the **arrive hop**: a return whose ancestor and template
are 2300 A.D. world saves at counter `0x3C` (after Robo's join) and whose source
stands on the End of Time save point at `0x4C` (after Spekkio's first talk,
before the grant), in either direction. The Factory, the R-Series, Proto Dome,
the gate and the End of Time arrival lie between them; the games save there only
at the Factory B1 save point, so the source is the next save the player can
make. Reports name stage `3b` for every hop of the window; every earlier hop
keeps its writes and its reasons (only the window label in them changed).

**Status.** The gameplay gate passed
([validation](story-crossing-3b-validation.md)): Legs G and H carried the
Factory stretch in both directions with Spekkio's grant continuing from each
output, and Leg I carried opened Factory chests both ways with no second item.
Robo-active End of Time rosters were recorded natively but are still refused.
Step 0 S0-0 passed: the plain
SNES → DS output booted on DS on the save point with the 2300 A.D. template's
field residue and matched a native End of Time save in every check
([findings](../../data/story_stage3b_s0.json)). Neither fallback was needed:
F1 (writing the native End of Time DS locals) and F2 (also the song bytes
`0x2082` and `0xD58`) are not part of the write set.

The arrive hop writes, from the source:

- the counter `0x4C` and the Factory and arrival bits as event bytes: `0x058&05`
  (Factory entered, Robo's console), `0x05C&20` (the B1 hatch), `0x0A8&40`
  (Gaspar's first talk), `0x1D0&03` (the password and the Power Core) and
  `0x150` from the template's Proto Dome choice (`0D` or `0E`) to `0C`, plus any
  admitted chest the leg opened, the Factory chests below, and the Arris Dome console and rat-password bits `0x0A4&61`/`0x0EC&61` when the leg changed them on a 2300 A.D. revisit before the Factory (the 2300 A.D. band admits them; they are not pinned after the Factory, where `0x0A4&20` varies by route);
- the three location tuples, and the save-point latch `0x1CF = 80` (the location
  writer sets it on this hop only, and only for the change `00` → `80`);
- the roster, copied from the source: a recorded End of Time layout (Crono,
  Marle and Lucca active in any order, then `82 81 03 80 80 80`); the joined
  mask stays `F8`;
- on DS output only, the world copies `0x2052..0x2055` of the R-Series drop
  (54,24), the save point's mode bytes `0x204A = 2`, `0x2050 = 0`,
  `0x2129 = 80`, and bit 0 of `0x2138` (`06` → `07`).

The template keeps every other byte: the DS locals (the game rewrote them to the
save point's values before the first input in S0-0), the DS world song `0x2082`
and field song `0xD58`, the SNES song `0x5AE`, the minimap, music history
`0x20B6`, bestiary, battle cursor memory and `0x14C`. Lucca or Marle, who stayed
behind in Proto Dome on the template, becomes active with the record the
ordinary character writes carry; Robo goes to the reserve. The membership loss
the ordinary party plan reports for that exchange is the only loss the hop
removes, and only when its values are exactly the source's and template's active
members and the source's members are the template's with the member who stayed
behind in for Robo.

Arrive rules (each refused conversion names its rule):

- **one boundary per conversion:** the ancestor must be at `0x3C` (`not
  supported in the 3b window: Robo's join and the End of Time in one
  conversion`) and the source at `0x4C` (`… reaching the End of Time and
  Spekkio's grant in one conversion`). Convert the join first, or a save made at
  the End of Time save point before the grant;
- **recorded End of Time rosters only:** the source and the planned output hold a
  recorded End of Time layout of their platform, and the joined mask `F8`
  (`roster is not a recorded End of Time layout for …`). A Robo-active End of
  Time party is refused until native `0x4C` saves record it on both platforms;
- **template party:** the template's roster and joined mask equal the
  ancestor's, the template holds a recorded join layout, and the ordinary party
  plan kept the template party only for the membership change (`template party
  differs from the ancestor`, `party plan preserved the target: …`);
- **pinned bits:** below `0x4C` every Factory and End of Time bit is clear, from
  `0x4C` on they are set (see the [Medina-to-Zombor
  pins](#stage-2d-window-medina-to-zombor)), and magic access is clear below
  `0x4D`; DS `0x2138` is `06` before the End of Time arrival and `07` from it;
- **L2':** the plan's story and location writes, applied to the template, pass
  the save-point test and hold the source's tuples and roster, and on DS output
  the recorded world copies and `0x2138 = 07` (`planned output fails the
  save-point test: …`, `planned output DS world copies are not the End of Time's
  recorded entry (432, 192)`).

Not supported in the 3b window (the conversion is refused):

- a save on the Factory B1 save point (`… a save inside the Factory (the B1 save
  point)`). Convert a save made at the End of Time save point;
- a 2300 A.D. world save made after entering the Factory, for example at
  counter `0x42` after the R-Series or `0x45` after the Proto Dome door scene:
  these are not window pairs, and a `0x3C` world save with a Factory bit names
  the Factory ban (`… entering the Factory (0x058)`);
- an End of Time save before Spekkio's first talk, counter `0x48` to `0x4B`
  (`… a save at the End of Time before Spekkio's first talk (counter 0x48 to
  0x4B)`). Talk to Spekkio, save at the save point, then convert;
- a world save before the End of Time with a world source from it on
  (`… crossing the End of Time on the world map in one conversion`);
- the Factory Crane Room console `0x058&20` or a crane code `0x058&40`
  (`… the Factory Crane Room console or a crane code (0x058&60)`). Use a
  default profile;
- a DS End of Time source whose world copies are not the R-Series drop's
  (`source DS world copies are not the End of Time's recorded entry (432, 192):
  the party left Proto Dome for the world map after 0x45 (a gate round trip
  before 0x4C)`).

Fallback: convert the save the ban names, or use a default profile, which keeps
the target's story, party, location and techs.

**Factory chests (change S3).** The arrive hop alone carries the Factory chests
a native save holds. The admission table keeps every Factory chest nominated, so
stage 1a, the 2300 A.D. band (where a Factory chest without the Factory bits is
no native state), the End of Time save point and the later world saves refuse
them, and so does the arrive hop for 124, 126 and 127, which no save holds:

| Chest | Event | Map, tile |
|---|---|---|
| 121 | `0x010&02` | `0x0E5` (Factory B1), (34,6) |
| 122, 123 | `0x010&04`, `0x010&08` | `0x0E6`, (27,49) and (9,47) |
| 125 | `0x010&20` | `0x0E7`, (6,22) |
| 128, 129 | `0x011&01`, `0x011&02` | `0x0E9`, (19,40) and (19,41) |
| 130 | `0x011&04` | `0x0EA`, (41,40) |
| 131 | `0x011&08` | `0x0EB`, (46,21) |
| 147, 148 | `0x013&08`, `0x013&10` | `0x103`, (62,40) and (62,41) |

Native play set 121 to 123 on both platforms and 125, 128 to 131, 147 and 148 on
DS only; no save holds 124, 126 or 127 (`0x0E7`, (35,8), (20,28) and (43,2)),
which stay refused until a native or gate save shows them set. The admission
rests on the chest rule proven on both ROMs; Leg I of the gate is its gameplay
acceptance. Other 2300
A.D. chests (120 in Lab 32, 132 to 134 in the Sewer Access, 139 to 146 in the
Geno Dome) stay nominated and are refused.

Risks: the world copies are written as the native constant, which assumes the
party did not walk out of the Proto Dome Portal and back between `0x45` and the
gate; a DS source with other copies is refused, a SNES source cannot show it.
`0x2082 = 05` (native `00`) survived a save-point re-save in S0-0 with no
visible effect; the first world-map entry after the hop belongs to Leg H. See
the [stage 3b evidence](../../data/story_stage3b_admission_evidence.json).

## Offline inventory fixture validation

The module runner converts fixtures in memory and writes a JSON report:

```sh
uv run python -m saveconv.games.chrono_trigger.transport_validation \
  local-data/runtime-probe/inventory-cases.json \
  --output local-data/runtime-probe/inventory-validation.report.json
```

The manifest path above is a placeholder. Its JSON object has `version: 1` and a
nonempty `cases` array. Each case supplies `id`, `direction` (`snes-to-ds` or
`ds-to-snes`), `profile`, `source`, `template`, and `expected_ordinary_counts`.
Both fixture objects contain `path`, lowercase SHA-256 `sha256`, and a one-based
`slot`. Paths resolve from the working directory. Expected counts use decimal
SNES item IDs as string keys, for example `{"189": 20, "199": 2}`; omit absent
items and all keys.

Optional case fields are validated strictly and checked against the decoded
output. `expected_first_two_characters` lists Crono's and Marle's
`learned_count`, `single_mask`, `total_tp` and `next_tech_tp`.
`expected_dual_group0` is the first dual-tech mask's transported `0xE0` bits.
`expected_household` gives the output's events `53`, `5D`, `5E` and `5F` as an
object with exactly those keys. `expected_output_sha256` is the lowercase
SHA-256 of the whole output file; record it only after checking the output's
protected regions independently, because it fingerprints every written byte.
A manifest may also carry a top-level `output_revisions` list. It records when
and why pinned outputs changed, with the previous hashes. It is provenance only:
neither the checker nor `release_check` reads or validates it.

On September 30, 2026 the DS tech-list registry write changed 22 SNES → DS
transport outputs, only by added registry bits plus the slot checksum. The 12
pinned cases were repinned and their `output_revisions` list the added bits.
These 10 changed cases have no pinned hash, so the manifests record no change:
`native-snes-post-cyclone-to-ds`, `native-snes-equipped-post-cyclone-to-ds` and
`native-snes-equipped-post-aura-to-ds` (early-party learning);
`native-snes-equipped-pre-aura-to-ds`, `played-snes-cyclone-return-to-ds` and
`played-snes-aura-return-to-ds` (early-party runtime);
`future-arrival-native-snes-to-ds`; `household-snes-food200-to-ds-precat` and
`household-snes-won-cat-to-ds-precat`; and `marle-growth-played-snes-return-to-ds`.
Played saves made from the earlier outputs remain historical evidence.
`strength_contract` names a `character`, and records `source_baseline`,
`template_baseline`, `source_item_quantity` and `template_item_quantity` for the
permanent strength baseline and Power Tab count. Both inputs must match it, and
the output must carry the source values. `sidecar` is a `{path, sha256}`
restoration sidecar; the case binds and applies it as `--sidecar-in` does, reports
its binding and per-entry restorations, and fails if it does not bind.
`ancestry` is provenance: its `direct_case` must name an opposite-direction case in the same manifest; the
optional `kind`, `source_kind`, `source_reload_case` and `endpoint` strings are
copied into the report unverified.

The runner checks fixture hashes, selected checksum, output size, changes only
at declared write/checksum bytes, exact expected ordinary counts and any optional
expectations above. Its exit
status is nonzero on failure. It creates no converted save files and does not
establish gameplay, item effects, or successful normal save/reload behavior.
Keep raw fixtures under ignored `local-data/` paths.

## Release-qualification summary

One command reruns every frozen `data/*_transport_cases.json` manifest through
the transport checker and every `data/*_reload_cases.json` manifest through the
[offline reload checker](runtime-reload-validation.md):

```sh
uv run python -m saveconv.games.chrono_trigger.release_check \
  --local-data /path/to/checkout/local-data \
  --output local-data/reports/release-check.json
```

Manifest payload paths start with `local-data/`; `--local-data` (default
`local-data`) replaces that prefix, so a worktree or clean clone can point at
another checkout's ignored payloads. `--data` defaults to `data`. The summary
lists each manifest as `pass`, `fail` or `unavailable` with per-case statuses and
totals. A case whose save or capture is absent is `unavailable`, not a failure;
`complete` is true only when every case ran and passed. `unchecked_case_fields`
names recorded case fields the checker does not read at all;
`provenance_case_fields` names fields, such as `ancestry`, that are only
link-checked and copied into the checker report. The exit status is nonzero only on
failures. Like the underlying checkers, a pass reproduces byte comparisons only;
see the [release scenario catalog](release-scenarios.md) for what each manifest
supports.

## Byte-diff interpretation

For the current safe write set, the expected pattern is:
- target-slot owned bytes change
- target-slot checksum changes
- non-target raw bytes stay unchanged
- `.dsv` footer/wrapper bytes stay stable unless the output artifact actually changes format

If a no-op owned-field conversion produces changed bytes outside that pattern, treat it as a regression.

## Research commands

These commands inspect saves without changing them. `snapshot-ds-raw` writes a
JSON inspection file next to the input unless `--out` is supplied:

```bash
uv run ct-convert inspect-ds-raw local-data/saves/chrono-trigger-ds/example.sav
uv run ct-convert snapshot-ds-raw local-data/saves/chrono-trigger-ds/example.sav
uv run ct-convert compare-ds-raw before.sav after.sav
uv run ct-convert summarize-ds-compare-reports local-data/**/*.compare.json
uv run ct-convert index-fixture-corpus local-data/saves
```

Treat `exploration` output as heuristic research support, not a stable semantic contract.
The corrected DS status subset, including MP and accuracy/evasion, appears in
`slots[].characters`, including total EXP, remaining EXP, growth baselines,
and base/effective max HP. Unmapped character bytes remain exploratory.
Confirmed DS timer seconds appear in `slots[].progress.timer`, and the
corroborated DS map/packed-position fields now appear in
`slots[].progress.world` and `slots[].progress.position` for checksum-valid
slots. `slots[].exploration.progress_candidates` still carries the raw timer
mirror, map, position, and era candidate report for research workflows.

For saved `compare-ds-raw` output, the most useful current exploration fields
are:
- `exploration.experiment_assessment.change_profile`: quick fixture-shape hint:
  `diagnostic_only`, `no_op_baseline`, `movement_bundle`,
  `progression_hotspot_probe`, `single_value_probe`, or `contaminated`
  `progression_hotspot_probe` is the narrow case: one confirmed progress value
  plus unknown slot-byte movement. Broader progress diffs still stay
  `contaminated`.
- `slot_changes[*].watch_window_hits`: which CT-012 hotspot windows the changed
  unknown ranges touched
- `slot_changes[*].status_candidate_family_hits`: whether the changed unknown
  ranges overlap the current CT-011 candidate families
- `summarize-ds-compare-reports ...`: rolls those two hit types up across a
  saved compare corpus

Treat those fields as triage aids for controlled fixtures and ROM-guided
follow-up, not as proof that a candidate byte family is write-owned.

## Developer quality gate

Before trusting a local change, the repo standard is:

```bash
uv run ruff check src tests docs
uv run basedpyright
uv run xenon --max-absolute C --max-modules B --max-average A src tests
uv run pytest -q
```

For focused local debugging, use:

```bash
make test-fast PYTEST_ARGS='tests/core/test_resolution.py -k continuation'
```

`make test-fast` runs `pytest` with `--no-cov`, which avoids the repo-wide
`100%` coverage gate during targeted iterations. Use `make test` or
`uv run pytest -q` before closing work.

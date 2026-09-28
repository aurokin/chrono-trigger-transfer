# Operator Guide

This is the shortest reliable path for using the shipped SNES -> DS converter.
The standard operator path is `auto-snes-to-ds`.

## Current fidelity boundary

The default profiles transfer current/base/effective HP, MP, level, total and
remaining EXP, growth baselines, base/current stats, and supported equipment; see
[character validation](character-fidelity-validation.md).
Earlier versions misidentified MP as level and used incorrect equipment order.
Learned techs, TP, and magic access now transfer together when confirmed and all
loadouts are representable. Under the default profiles, story/location progression comes from the template;
default forward inventory merging also retains template-only items. The opt-in
source inventory policy below removes ordinary items absent from the source. Recreate experimental
outputs made with the old mapping before interpreting their gameplay results.

The selected DS destination slot must have a valid checksum. Non-target empty
or invalid slots stay byte-identical; the writer does not repair them.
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
have valid checksums and clean raw inventories. Unknown/dummy/DS-only IDs,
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

The runner checks fixture hashes, selected checksum, output size, changes only
at declared write/checksum bytes, and exact expected ordinary counts. Its exit
status is nonzero on failure. It creates no converted save files and does not
establish gameplay, item effects, or successful normal save/reload behavior.
Keep raw fixtures under ignored `local-data/` paths.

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

## Quality Gate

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

## Standard Workflow

For most users and most validation runs, start here:

```bash
uv run ct-convert auto-snes-to-ds \
  --snes source.srm \
  --snes-slot 1 \
  --out result.sav \
  --json-report result.report.json
```

This path:

- ranks the curated DS template catalog
- auto-selects the best current template anchor
- runs the conversion
- records template and template-band validation in the report
- prints a concise stderr summary with the selected template and overall outcome

## Dry Run First

Use dry-run to inspect the resolved plan and template choice before writing:

```bash
uv run ct-convert auto-snes-to-ds \
  --snes source.srm \
  --snes-slot 1 \
  --dry-run \
  --json-report result.report.json
```

Use the manual workflow only when you need to supply a specific template
yourself:

```bash
uv run ct-convert snes-to-ds \
  --snes source.srm \
  --snes-slot 1 \
  --ds-template template.sav \
  --ds-slot 1 \
  --dry-run
```

This prints the resolved conversion plan JSON.

## Profile Overrides

The standard operator workflow is `auto-snes-to-ds`, and that path already uses
the broad default migration surface behind template-selection policy gates. The
manual `snes-to-ds` command stays conservative by default so a hand-picked
template does not silently widen write ownership. Use `--target-profile` when
you intentionally want to override that manual default:

```bash
uv run ct-convert snes-to-ds \
  --snes source.srm \
  --snes-slot 1 \
  --ds-template template.sav \
  --ds-slot 1 \
  --target-profile chrono_trigger.ds.safe_v1 \
  --dry-run \
  --json-report result.report.json
```

Use `chrono_trigger.ds.safe_v1` when you want the conservative manual surface.
Use `chrono_trigger.ds.default` or the compatibility alias
`chrono_trigger.ds.safe_v2` only when you intentionally want the broader write
surface on a manually chosen template.

## Ambiguous Template Inputs

If wrapper detection is ambiguous, use an explicit override:

```bash
uv run ct-convert snes-to-ds ... --template-raw
uv run ct-convert snes-to-ds ... --template-dsv
```

If the input looks like a malformed real `.dsv`, the command fails loudly instead of silently treating it as raw.

## Report Shape

`--json-report` writes the machine-readable conversion report described by:
- [conversion-report.schema.json](../../schemas/conversion-report.schema.json)

High-value fields:
- `status`: `ok`, `warning`, or `error`
- `meta`: source/target format, target profile, source slot, target slot
- `outcome_summary`: concise grouped summary of what transferred, what stayed preserved, what remains blocked, and the current continuation posture
- `sidecar_recommendation`: whether the plan recommends a lossy sidecar, which filename suffix it expects, and which payload sections should be present once sidecar emission exists
- diagnostics: detailed field-path and planner output for exact ownership, preserved template details, and blocked reasons
- `issues`, `assumptions`, `losses`, `warnings`: why the run was not exact
- `byte_diff_summary`: changed ranges for the emitted artifact
- `template_compatibility`: progression-band-aware scoring of the selected DS
  template against the SNES source

For default migration runs, pay special attention to:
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

Right now this scoring is conservative and template-oriented. It does not mean
the converter owns DS story/event writes; it means the chosen template looks
more or less believable as a preserved progression anchor.

Any non-`compatible` template verdict now raises report severity to at least
`warning`, even when the owned write plan itself is otherwise clean.

Treat `outcome_summary` as the operator-facing surface. The lower-level arrays
like `mapped_fields`, `preserved_target_features`, and
`blocked_field_groups` remain in the report so automation and debugging can
inspect exact planner output without forcing users to read raw internals first.

## Rank Curated DS Templates

Use the curated catalog when you want to inspect candidate templates manually
before writing:

```bash
uv run ct-convert rank-ds-templates \
  --snes source.srm \
  --snes-slot 1
```

Useful flags:

```bash
uv run ct-convert rank-ds-templates ... --top 3
uv run ct-convert rank-ds-templates ... --exclude-supporting-only
```

The output is JSON with:
- `source`: the SNES input path and slot
- `source_party`: the normalized SNES active-party shape used for ranking
- `source_band`: the inferred coarse SNES progression band
- `ranked_templates`: best-to-worst curated DS template candidates

Each ranked candidate now also includes:
- `compatibility`: the progression-band score and reasons
- `selection_policy`: whether the candidate is allowed by default, requires an
  override for real writes, or is blocked
- `selection_summary`: compact operator label:
  `trusted`, `override-only`, or `blocked`
- `recommended_command`: the shortest next command for that candidate,
  typically `auto-snes-to-ds` or
  `auto-snes-to-ds --allow-untrusted-template`
- `party_match`: whether the candidate active party exactly matches, nearly
  matches, or only partially overlaps the source party
- `candidate.family_id`: the underlying fixture family
- `candidate.spawn_safety`: the current safe-spawn profile for that anchor.
  This currently feeds operator policy and reporting, not direct progression
  writes.

For the crowded `late_open_hub` (`464`) band, ranking now also uses tracked
family-level cues. That means broad corroborated families like `dethguild` and
clean three-slot corroboration like `18394` sort ahead of mixed-band or
single-slot families when compatibility, party shape, and anchor safety are
otherwise tied.

Use this when you want to inspect the ranked options yourself before writing.

## Validate The Curated Template Catalog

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

## Batch Auto-Migration Dry Runs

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
template compatibility, outcome summary, and any per-slot failure.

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

Within the same score tier, ranking now surfaces distinct fixture families
before extra slots from the same file. That makes the top few results more
useful when you are comparing candidate templates by hand. It also prefers
safer spawn anchors over mixed or supporting-only families inside the same
band, so the top-ranked endgame results stay closer to the recurring
`474 / (11, 60)` family than to the staged `18484` before-state outlier.

Optional flags for the standard auto workflow:

```bash
uv run ct-convert auto-snes-to-ds ... --target-profile chrono_trigger.ds.safe_v2
uv run ct-convert auto-snes-to-ds ... --target-profile chrono_trigger.ds.safe_v1
uv run ct-convert auto-snes-to-ds ... --exclude-supporting-only
uv run ct-convert auto-snes-to-ds ... --allow-untrusted-template
uv run ct-convert auto-snes-to-ds ... --output-dsv
uv run ct-convert auto-snes-to-ds ... --dry-run
```

`auto-snes-to-ds` currently uses the curated catalog in
[ds_template_catalog.json](../../src/saveconv/data/ds_template_catalog.json).
It blocks a best-ranked template when the selection policy marks it
`incompatible`. For real writes, a best-ranked template that is only `risky`,
`unknown`, `supporting_only`, or only conditionally spawn-safe now requires
`--allow-untrusted-template`. Dry-run remains allowed without the override so
you can inspect the report before writing.

On successful runs, `auto-snes-to-ds` now also prints concise stderr summaries
showing:
- selected template id
- fixture family
- compatibility class
- party-match class
- spawn-safety level
- selection policy and whether an override was used
- grouped migration outcome:
  transferred
  preserved
  blocked
  continuation status
  preservation posture counts when preserved fields are grouped strongly enough
  to summarize

Current continuation-status meanings:
- `trusted`: the selected curated template was allowed without override, the
  post-write output still matches that template band, and source/output
  compatibility remained `compatible`
- `risky`: the run still produced a usable artifact, but it depended on an
  override-only template, a merely risky compatibility match, or a post-write
  band shift
- `unknown`: the output reparsed, but post-write validation could no longer
  classify the resulting DS slot into a supported target/output progression
  band
- `blocked`: the selected template or compatibility posture failed current
  policy hard enough that the run should not be treated as a believable
  continuation

Typical report combinations:

```json
{
  "template_compatibility": { "classification": "compatible" },
  "template_band_validation": { "classification": "matches_template" },
  "outcome_summary": { "continuation_status": "trusted" }
}
```

```json
{
  "template_selection": {
    "selection_policy": { "action": "require_override" }
  },
  "template_band_validation": { "classification": "matches_template" },
  "outcome_summary": { "continuation_status": "risky" }
}
```

```json
{
  "template_compatibility": { "classification": "compatible" },
  "template_band_validation": { "classification": "unknown" },
  "outcome_summary": { "continuation_status": "unknown" }
}
```

## Manual Template Workflow

Use `snes-to-ds` when you already know which template you want:

```bash
uv run ct-convert snes-to-ds \
  --snes source.srm \
  --snes-slot 1 \
  --ds-template template.sav \
  --ds-slot 1 \
  --out result.sav \
  --json-report result.report.json
```

When the template is already wrapped, output matches the input by default:

```bash
uv run ct-convert snes-to-ds \
  --snes source.srm \
  --snes-slot 1 \
  --ds-template template.dsv \
  --ds-slot 1 \
  --out result.dsv
```

Overrides:

```bash
uv run ct-convert snes-to-ds ... --output-raw
uv run ct-convert snes-to-ds ... --output-dsv
```

For auto-selected runs, `--json-report` now includes:
- `template_compatibility`: why the chosen template was compatible, risky, or unknown
- `template_selection`: which curated template was selected, its rank, whether
  it was auto-selected, what fixture family it came from, what selection policy
  applied, how its party shape matched the source slot, and which safe-spawn
  profile it carries
- `template_band_validation`: for real writes only, whether the emitted DS
  slot still reparses into the selected template band after patching

`template_band_validation` is omitted on dry-run because no output artifact
exists yet to reparse.

Current `template_band_validation.classification` values:
- `matches_template`: the emitted DS slot stayed in the selected template band
- `shifted`: the emitted DS slot reparsed into a different supported target
  band
- `unknown`: the emitted DS slot still reparsed, but the resulting map/position
  did not land in a supported target/output progression band

This means an output can still have decoded `progress.world` and
`progress.position` values while `template_band_validation` remains
`unknown`; the unknown state is about progression-band classification, not
about DS read-side parse failure.

Example report excerpt for a band shift:

```json
{
  "template_band_validation": {
    "classification": "shifted",
    "selected_template_band": { "band_id": "early_present" },
    "output_band": { "band_id": "final_approach" }
  },
  "outcome_summary": { "continuation_status": "risky" }
}
```

## Byte-Diff Interpretation

For the current safe write set, the expected pattern is:
- target-slot owned bytes change
- target-slot checksum changes
- non-target raw bytes stay unchanged
- `.dsv` footer/wrapper bytes stay stable unless the output artifact actually changes format

If a no-op owned-field conversion produces changed bytes outside that pattern, treat it as a regression.

## Read-Only DS Research Commands

These are still useful while DS semantic work is incomplete:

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
Confirmed DS timer seconds now appear in `slots[].progress.timer`, and the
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
- `summarize-ds-compare-reports ...`: now rolls those two hit types up across a
  saved compare corpus

Treat those fields as triage aids for controlled fixtures and ROM-guided
follow-up, not as proof that a candidate byte family is write-owned.

## Reverse DS -> SNES Commands

The repo now has both a minimal reverse write path and a reverse dry-run path
for the current DS -> SNES surface.

Real write path:

```bash
uv run ct-convert ds-to-snes \
  --ds local-data/saves/chrono-trigger-ds/example.sav \
  --ds-slot 1 \
  --snes-template local-data/saves/chrono-trigger-snes/example.srm \
  --snes-slot 1 \
  --out out.srm \
  --json-report reverse-report.json
```

Dry-run/report path:

```bash
uv run ct-convert ds-to-snes-report \
  --ds local-data/saves/chrono-trigger-ds/example.sav \
  --ds-slot 1 \
  --json-report reverse-report.json
```

Current default reverse write ownership:

- names
- Epoch name
- gold
- save count
- active party
- play time
- confirmed character fields, including growth baselines, EXP, HP/MP, combat stats, and shared equipment
- shared ordinary bag items; key items and unknown template IDs remain preserved

Unrepresentable equipment or EXP preserves the entire destination character.
Tech state transfers as a guarded unit, preserving opaque bits. Active-party
changes under the default profile only reorder the same unique members; other changes preserve the target
and report loss. Default story/location and party availability remain template state.
Inactive roster bytes `0x80..0x86` retain a character identity and are preserved
at their template positions. A departure encoding such as `[00,02,84]` therefore
decodes as Crono and Lucca; reordering them leaves `84` intact. Inactive holes do
not hide later active members. Unknown IDs `0x87..0xFF` or missing/inconsistent
native positions prevent sparse-party reordering. This follows the static
[SNES](../../data/snes_rescue_scene_evidence.json) and
[DS](../../data/ds_rescue_scene_evidence.json) rescue handlers; native departure
save/reload validation is still pending.

Names that cannot fit the destination encoding preserve that individual template
name and report the lost source text. SNES has five encoded glyphs plus a terminator; DS has ten
Shift_JIS bytes. For example, four SNES ellipsis glyphs expand to twelve periods
and cannot fit the DS field. See [partial round-trip invariants](roundtrip-invariants.md).

The opt-in Cathedral exception is described above. Reverse
default JSON reports describe each unsupported field and DS-only loss:
- DS-only/unmapped items are reported as losses.
- Silver Points and Cat Food exist on both platforms. Their target values are
  preserved and reported explicitly because fair and household state do not yet
  have coherent transfer ownership; see the [fair-history audit](fair-history-validation.md).
- Inventory counts clamp to 99 with loss; over-capacity or malformed inventories
  block bag writes. Source key-item differences are reported while template key
  items are retained.

Current reverse reports also expose `sidecar_recommendation` so tooling can see
that lossy DS-only details should eventually land in a
`*.saveconv.sidecar.json` payload even before actual sidecar writing exists.

The strict source inventory profiles reject the uncertain inventory cases above
instead of clamping or dropping them; their contract is described near the top
of this guide.

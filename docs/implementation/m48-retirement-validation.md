# M48 profile retirement

November 15, 2026. [Machine-readable evidence](../../data/m48_retirement_validation.json).
The owner approved removing compatibility surfaces; Steam profiles are unchanged.

Only `chrono_trigger.{ds,snes}.campaign` (carry the playthrough) and `*.default`
(keep destination story, `--keep-destination-story`) remain. CLI `convert`, the
explicit direction commands and `web.py` resolve those same profiles. Neither
kept profile has checkpoint policy or fingerprint-bound planner passes.

Both choices reach names/resources, party, characters/techs, inventory, progress,
options, sidecar restoration and selected-slot writers. SNES → DS also reaches
tech registry, displaced gear and DS history. Campaign selects source-exact bag
planning and adds campaign events/locations/roster/keys, vehicles, confiscation
stash, cycle rules and DS derivations. Player-state profiles retain merge inventory
forward, shared-count replacement reverse, and reorder-only party behavior.
Compatibility scoring/progression bands and story admission/reporting remain
reachable for destination-story diagnostics; they never authorize story writes.

Removed: eighteen obsolete profiles/aliases; Cathedral, rescue, cat/candy,
Silver Points and household planners/fingerprints; catalog ranking, selection,
validation and batch modules/package data; template-free reverse-report command;
selection report/schema fields; their tests and frozen transport manifests.
SourceInventoryPlanner stays because campaign uses it. Synthetic restricted test
profiles stay to isolate planner/writer ownership; they are not registered choices.
The test-only synthetic save layouts stay because campaign tests use them.

The baseline release check passed **1,040** cases. After removal **944** pass,
zero fail/unavailable, `passed=true`, `complete=true`: the same **104** campaign/
player-state transport cases with unchanged expected hashes and complete records,
and **840** byte-identical reload cases. Removed per-profile counts: DS/SNES
source_inventory **37/36**, Cathedral **1/2**, rescue **1/2**, cat/candy **4/4**,
Silver Points **2/3**, household **2/2**; other retired profiles had no active freezes.
The JSON inventories every retained case/hash and every removed manifest. Old
per-step archived freezes were also removed; **103** legacy input records/count
expectations remain in `campaign_legacy_inputs.json` and still run under campaign.
Raw evidence data and runtime sessions remain; reload manifests check observations,
not obsolete profile execution, so they remain release checks.

The FIX-SMALL full-corpus sweep was run before and after: **212** entries and all
per-slot results, refusal messages, bound returns, changed offsets and the residual
census are identical. The JSON includes the results and both sweep hashes.
No new tests were added; existing general tests were migrated to retained or
synthetic ownership profiles, while tests for removed behavior were deleted.

Retained research commands: `inspect-{ds,snes}-raw`, `snapshot-{ds,snes}-raw`
(read/native mapping evidence), `compare-ds-raw`, `summarize-ds-{compare,inspection}-reports`
(diff aggregation), `validate-ds-runtime-crosswalk` (live conversion diagnostics),
`probe-fixture`, `index-fixture-corpus`, `validate-fixture-manifest` (corpus integrity).
These serve continuing format research and campaign validation independently of catalogs.

T0 exits 0: 4,272 passed/5 skipped with private data, 2,883 passed/1,394 skipped
without it; both reach 100% statement and branch coverage. Ruff, types, xenon,
leak scan and whitespace checks pass. Removed lines/files: src 4,565/12, tests
7,811/7, data 8,237/27 (before adding this evidence and the preserved input map).
Wheel: 416,870 → 376,447 bytes. Full inventories and sizes are in the JSON.
No emulator, browser, cross-platform or fresh gameplay validation was performed.
The two legacy inputs missing at baseline still skip. Question for the lead:
should destination-story mode eventually offer source-exact inventory too? M48
preserves its existing behavior, including forward destination-item retention.

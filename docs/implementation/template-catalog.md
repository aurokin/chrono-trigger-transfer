# DS Template Catalog

This note defines the first curated DS template pool for playable migration.

It is intentionally conservative. The goal is not to catalog every checksum-
valid DS slot in the archive. The goal is to define the candidate set that
template ranking and selection are allowed to treat as real migration anchors.

Machine-readable source of truth:

- [ds_template_catalog.json](/home/auro/code/chrono_trigger_transfer/data/ds_template_catalog.json)

Supporting evidence:

- [progression_band_model.json](/home/auro/code/chrono_trigger_transfer/data/progression_band_model.json)
- [real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md)
- `local-data/agent-ingest/claude-findings/ct-012-progression-bands.md`
- `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json`

## Selection Roles

- `primary`: preferred anchor for a band when ranking has an equally plausible
  same-band choice
- `alternate`: trusted same-band fallback that can still participate in ranking
- `supporting_only`: supporting evidence only; may be shown, but should not be
  treated like a trusted anchor

## Fixture Families

- `family_id` groups candidates that come from the same underlying save file or
  fixture family
- the catalog now also carries top-level family metadata, including family-wide
  notes and any tracked same-band ranking cues
- ranking now prefers distinct `family_id` values within the same score tier
  before it surfaces multiple near-duplicate slots from the same file
- this does not change the best candidate for auto-pick; it makes the ranked
  list more useful when comparing the top few options
- for `late_open_hub`, family metadata now distinguishes:
  - broad corroborated slotsets like `dethguild`
  - clean three-slot corroboration like `18394`
  - cross-region corroboration like `gbatemp_jp`
  - weaker mixed-band or single-slot families like `18490` and `18311`

## Active Party Shapes

- `active_party` records the normalized DS party shape for each curated
  template slot
- ranking now uses this as one of its strongest same-band tie breakers
- rank output exposes both `source_party` and per-candidate `party_match`, so
  operators can see when a candidate wins because its active party is an exact
  or near match for the SNES source slot
- this remains anchor-selection metadata, not new ownership for DS party or
  progression fields beyond the existing verified write surface

## Spawn Profiles

Machine-readable source of truth:

- [safe_spawn_model.json](/home/auro/code/chrono_trigger_transfer/data/safe_spawn_model.json)

Current profiles:

- `early_present_anchor`: trusted low-progress anchor
- `late_open_hub_anchor`: trusted broad late-game anchor
- `final_approach_stable_anchor`: conditional endgame anchor for the recurring
  era-3 `474 / (11, 60)` family
- `final_approach_mixed_supporting`: supporting-only endgame profile for the
  current mixed-era `18484` before-state outlier
- `present_secondary_supporting`: supporting-only sparse anchor

These profiles now inform default template-selection policy and report output.
They are still not new direct write ownership for map, position, era, or story
bytes, and they do not yet change compatibility scoring.

## Current Catalog

### Early Present

Primary:
- `gbatemp_jp_slot1`

Trusted alternates:
- `gamefaqs_18484_slot1`
- `gamefaqs_18484_slot2`

Supporting only:
- `reddit_drastic_slot1`

Why:
- `496` with anchor positions near `(53, 29)` and `(55, 35)` is the cleanest
  current early-game DS family
- the Reddit fixture is still useful evidence, but its off-anchor position and
  noisier state make it a bad primary template

### Late-Open Hub

Primary:
- `dethguild_slot1`

Trusted alternates:
- `dethguild_slot2`
- `dethguild_slot3`
- `gbatemp_jp_slot2`
- `gamefaqs_18490_slot3`
- `gamefaqs_18311_slot1`
- `gamefaqs_18394_slot1`
- `gamefaqs_18394_slot2`
- `gamefaqs_18394_slot3`
- `gamefaqs_22851_slot1`
- `gamefaqs_22851_slot3`

Why:
- `464 @ (24, 22)` is the broadest and strongest current DS template family
- this band is the best current default for late/open progression templates

### Final Approach

Primary:
- `gamefaqs_18485_slot1`

Trusted alternates:
- `gamefaqs_18485_slot2`
- `gamefaqs_18485_slot3`
- `gamefaqs_18486_slot1`
- `gamefaqs_18486_slot2`
- `gamefaqs_18486_slot3`
- `gamefaqs_18490_slot1`

Supporting only:
- `gamefaqs_18484_slot3`

Why:
- `474 @ (11, 60)` is the clearest current final-approach family
- the recurring era-3 `18485` / `18486` / `18490` family is safer than the
  staged `18484` before-state outlier
- it is good enough for preserved-template endgame migration, even though era
  semantics inside that family are still unresolved for writes

### Present Secondary

Supporting only:
- `gamefaqs_18490_slot2`
- `gamefaqs_22851_slot2`

Why:
- `502` looks real, but the corpus is still too sparse to elevate it into the
  trusted catalog
- these entries should remain fallback context until more compatible fixtures
  appear

## Current Rules

- ranking should prefer `primary` over equally plausible `alternate`
  candidates in the same band
- ranking should prefer any trusted same-band template over a
  `supporting_only` template
- ranking should prefer distinct fixture families before same-tier duplicate
  slots from the same file
- ranking should prefer stronger party-shape matches within the same
  compatibility tier
- ranking should prefer safer spawn profiles within the same compatibility tier
- within `late_open_hub`, ranking should prefer stronger tracked family cues
  before weaker mixed-band or single-slot corroboration
- `present_secondary` should not outrank `early_present` unless the trusted
  early-present family is unavailable
- source-side SNES progression bands remain planning signals; this catalog does
  not widen DS write ownership for world, era, map, position, or story bytes

## Next Step

This catalog is the input for the next code-bearing phase:

- build a template candidate model
- rank multiple templates for one SNES source slot
- validate the emitted output as "playable but template-dependent"

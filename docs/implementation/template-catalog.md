# DS Template Catalog

This reference describes the curated DS anchors used by `rank-ds-templates` and
`auto-snes-to-ds`. Ranking, selection policy and post-write band checks are
implemented. They compare preserved progression anchors; they do not establish
gameplay fidelity or transfer source story state.

For commands, start with the [operator guide](operator-guide.md#catalog-assisted-forward-workflow).
For demonstrated gameplay and remaining work, see [project status](../overview/project-status.md)
and the [roadmap](../overview/roadmap.md).

Only metadata ships in the repository. The referenced raw save files must exist
locally under ignored `local-data/` paths. A fresh clone cannot run auto-selection
without those payloads; manual conversion accepts the user's own destination save.

Machine-readable source of truth:

- [ds_template_catalog.json](../../src/saveconv/data/ds_template_catalog.json)

Supporting evidence:

- [progression_band_model.json](../../src/saveconv/data/progression_band_model.json)
- [real-save-validation.md](real-save-validation.md)
- `local-data/agent-ingest/claude-findings/ct-012-progression-bands.md`
- `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json`

## Selection Roles

The words `trusted` and `primary` below are catalog classifications, not claims
that these archive saves have completed the project's gameplay acceptance gates.
Selection policy can still require an override for a catalog-trusted anchor,
notably the conditional final-approach family.

- `primary`: preferred anchor for a band when ranking has an equally plausible
  same-band choice
- `alternate`: trusted same-band fallback that can still participate in ranking
- `supporting_only`: supporting evidence only; may be shown, but should not be
  treated like a trusted anchor

## Fixture Families

- `family_id` groups candidates that come from the same underlying save file or
  fixture family
- the catalog carries top-level family metadata, including family-wide
  notes and any tracked same-band ranking cues
- ranking prefers distinct `family_id` values within the same score tier
  before it surfaces multiple near-duplicate slots from the same file
- this does not change the best candidate for auto-pick; it makes the ranked
  list more useful when comparing the top few options
- for `late_open_hub`, family metadata distinguishes:
  - broad corroborated slotsets like `dethguild`
  - clean three-slot corroboration like `18394`
  - cross-region corroboration like `gbatemp_jp`
  - weaker mixed-band or single-slot families like `18490` and `18311`

## Active Party Shapes

- `active_party` records the normalized DS party shape for each curated
  template slot
- ranking uses this as one of its strongest same-band tie breakers
- rank output exposes both `source_party` and per-candidate `party_match`, so
  operators can see when a candidate wins because its active party is an exact
  or near match for the SNES source slot
- this remains anchor-selection metadata, not new ownership for DS party or
  progression fields beyond the existing verified write surface

## Spawn Profiles

Machine-readable source of truth:

- [safe_spawn_model.json](../../src/saveconv/data/safe_spawn_model.json)

Current profiles:

- `early_present_anchor`: trusted low-progress anchor
- `late_open_hub_anchor`: trusted broad late-game anchor
- `final_approach_stable_anchor`: conditional endgame anchor for the recurring
  era-3 `474 / (11, 60)` family
- `final_approach_mixed_supporting`: supporting-only endgame profile for the
  current mixed-era `18484` before-state outlier
- `present_secondary_supporting`: supporting-only sparse anchor

These profiles inform default template-selection policy and report output.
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
- selection remains conditional; catalog agreement does not establish endgame
  continuation, and era semantics remain unresolved for writes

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

## Validation and future changes

Run `uv run ct-convert validate-ds-template-catalog` before relying on local
payloads. It checks the tracked claims against available save bytes; use
`--root <path>` when resolving them outside the repository root. This is a
metadata/parse check, not a game load or save/reload test.

The current pool contains 25 slots across four progression bands. Expanding it
requires provenance and corroborated map, position, party and band metadata.
Promoting an anchor to a gameplay-supported scenario additionally requires the
normal gameplay and fresh-reload evidence described in the
[runtime validation contract](runtime-reload-validation.md). The campaign and
character priorities in the roadmap remain separate from catalog ranking.

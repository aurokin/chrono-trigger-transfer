# Next-Phase Program

This note turns the current committed state, local evidence archive, and remaining
roadmap work into one executable program.

The goal is to use everything we already have before treating new fixture hunting
as a blocker.

## Scope

This program is the bridge between:
- the current shipped/default `chrono_trigger.ds.default` SNES -> DS migration surface,
- the remaining legacy compatibility/debug profile boundaries,
- the normalized local archive in
  `local-data/agent-ingest/claude-findings/`,
- and the remaining roadmap items from `CT-011` onward.

The current product-facing objective is now documented separately in
[playable-migration-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/playable-migration-plan.md).
That note should drive prioritization whenever there is a tradeoff between
generic reverse engineering and making the converter produce a genuinely useful
DS continuation save.

The concrete implementation sequence for that product branch is now captured in
[template-selection-and-playable-validation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/template-selection-and-playable-validation-plan.md).
That note should drive the next code-bearing phase unless new fixture evidence
materially changes the progression model.

## Inputs We Already Have

### Tracked repo truth

- [plans/task-board.yaml](/home/auro/code/chrono_trigger_transfer/plans/task-board.yaml)
- [docs/implementation/status-block-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-block-validation.md)
- [docs/implementation/progress-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-validation.md)
- [docs/reference/research-summary.md](/home/auro/code/chrono_trigger_transfer/docs/reference/research-summary.md)
- [data/confirmed_ds_offsets.json](/home/auro/code/chrono_trigger_transfer/data/confirmed_ds_offsets.json)
- [src/saveconv/games/chrono_trigger/crosswalk.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/crosswalk.py)

### Local evidence archive

- [ingest-audit.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ingest-audit.md)
- [ct-ds-triage.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ct-ds-triage.md)
- [ct-011-ct-012-corpus-matrix.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md)
- [ct-011-mp-candidate-hunt.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ct-011-mp-candidate-hunt.md)
- [ct-012-story-hotspots.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ct-012-story-hotspots.md)
- [ds-item-id-analysis.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ds-item-id-analysis.md)
- [ds-stat-block-analysis.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ds-stat-block-analysis.md)
- [ds-location-analysis.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ds-location-analysis.md)
- [ds-binary-diff-summary.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ds-binary-diff-summary.md)
- [save-inventory.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/save-inventory.md)
- [phase2-conversion/inventory-conversion.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/phase2-conversion/inventory-conversion.md)

### Canonical local fixture sets

- [fixtures.ds.manifest.json](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json)
- [fixtures.snes.manifest.json](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/saves/fixtures.snes.manifest.json)
- [public SNES archives manifest](/home/auro/code/chrono_trigger_transfer/local-data/saves/chrono-trigger-snes/public-archives/fixtures.manifest.json)

## Phase Structure

## Pass 1: Exhaust The Archive

The first pass is evidence exploitation and validation closure. It should happen
before any new broad implementation push.

### Stream A — Archive Exploitation

Objective:
- classify every remaining preserved artifact as actively useful, supporting-only,
  or archival-only.

Local inputs:
- `local-data/agent-ingest/claude-findings/saves/gamefaqs/*`
- `local-data/agent-ingest/claude-findings/saves/chrono_trigger_desmume.ds1`
- `local-data/agent-ingest/claude-findings/saves/chrono_trigger_desmume_flash_extracted.bin`
- `local-data/agent-ingest/claude-findings/saves/snes-additional/*`
- `local-data/agent-ingest/claude-findings/saves/steam/*`

Repo-facing file targets:
- [docs/reference/research-summary.md](/home/auro/code/chrono_trigger_transfer/docs/reference/research-summary.md)
- [docs/implementation/real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md)
- [local-data/README.md](/home/auro/code/chrono_trigger_transfer/local-data/README.md)

Expected outputs:
- one archive-usage note describing what still needs mining
- one explicit disposition for DeSmuME artifacts
- one explicit disposition for the Steam corpus now that archived `.bin`
  decryption is possible
- one shortlist of additional DS and SNES artifacts worth promoting into active validation

Unlocks:
- clearer fixture priorities for CT-011 and CT-012
- better SNES regression inputs
- decision on whether Steam deserves active cross-reference work versus future
  target incubation only, now that the archive is decryptable

### Stream B — CT-011 Validation Closure

Objective:
- close as much of DS status-block work as the current corpus can actually justify.

Open questions:
- can `current_mp` be corroborated at all?
- does EXP stay preserve-target permanently for the current corpus?
- can bytes `+0x16/+0x17` and `+0x48/+0x49` be reclassified from generic exploration?

Primary inputs:
- [status-block-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-block-validation.md)
- [ct-011-ct-012-corpus-matrix.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md)
- [ct-011-mp-candidate-hunt.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ct-011-mp-candidate-hunt.md)
- [ds-stat-block-analysis.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ds-stat-block-analysis.md)

Repo-facing file targets:
- [docs/implementation/status-block-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-block-validation.md)
- [docs/reference/research-summary.md](/home/auro/code/chrono_trigger_transfer/docs/reference/research-summary.md)
- [data/confirmed_ds_offsets.json](/home/auro/code/chrono_trigger_transfer/data/confirmed_ds_offsets.json)
- [src/saveconv/games/chrono_trigger/adapters/ds.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/ds.py)
- [src/saveconv/games/chrono_trigger/adapters/ds_analysis.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/ds_analysis.py)
- related adapter/CLI tests

Expected outputs:
- explicit closure note for MP: corroborated field or no viable candidate in current corpus
- explicit EXP decision: promote, keep provisional-on-read, or freeze as preserve-target
- explicit byte-pair classification: derived/mirror candidate or permanently exploratory for current v2 scope

Unlocks:
- honest closure of CT-011 as far as current evidence allows
- cleaner boundary for any future migration-surface widening

### Stream C — CT-012 Validation Closure

Objective:
- close as much of DS progress/location/story work as the current corpus supports.

Open questions:
- can `0x204A` become a stable era/world field?
- can story/event-heavy regions be narrowed further with the current compare pairs?
- is any further read-side promotion justified beyond timer, map ID, and packed position?

Primary inputs:
- [progress-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-validation.md)
- [ct-011-ct-012-corpus-matrix.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md)
- [ct-012-story-hotspots.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ct-012-story-hotspots.md)
- [ds-location-analysis.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ds-location-analysis.md)
- [chrono-trigger.18484__vs__18485.compare.json](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/saves/gamefaqs/chrono-trigger.18484__vs__18485.compare.json)

Repo-facing file targets:
- [docs/implementation/progress-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-validation.md)
- [docs/reference/research-summary.md](/home/auro/code/chrono_trigger_transfer/docs/reference/research-summary.md)
- [data/confirmed_ds_offsets.json](/home/auro/code/chrono_trigger_transfer/data/confirmed_ds_offsets.json)
- [src/saveconv/games/chrono_trigger/adapters/ds.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/ds.py)
- [src/saveconv/games/chrono_trigger/adapters/ds_analysis.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/ds_analysis.py)
- related adapter/CLI tests

Expected outputs:
- explicit era decision: promote on read or keep exploratory
- narrower story/event hotspot note
- explicit statement about whether current CT-012 work is evidence-exhausted or still yielding value

Unlocks:
- honest closure of CT-012 as far as current evidence allows
- clearer separation between location semantics and story/event semantics

### Stream D — SNES Corpus Hardening

Objective:
- use the broader SNES public corpus more aggressively for parser and regression confidence.

Primary inputs:
- [fixtures.snes.manifest.json](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/saves/fixtures.snes.manifest.json)
- [public SNES archives manifest](/home/auro/code/chrono_trigger_transfer/local-data/saves/chrono-trigger-snes/public-archives/fixtures.manifest.json)
- `local-data/agent-ingest/claude-findings/saves/snes-additional/*`

Repo-facing file targets:
- [src/saveconv/games/chrono_trigger/adapters/snes_analysis.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/adapters/snes_analysis.py)
- [tests/games/chrono_trigger/adapters/test_snes_analysis.py](/home/auro/code/chrono_trigger_transfer/tests/games/chrono_trigger/adapters/test_snes_analysis.py)
- [tests/games/chrono_trigger/adapters/test_snes.py](/home/auro/code/chrono_trigger_transfer/tests/games/chrono_trigger/adapters/test_snes.py)
- [docs/implementation/real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md)

Expected outputs:
- a larger documented regression-grade SNES subset
- stronger real-fixture parser invariants
- better confidence in SNES-side progress interpretation

Current status:
- the normalized local archive now has a shortlist-backed SNES regression subset
  under `local-data/agent-ingest/claude-findings/saves/fixtures.snes.manifest.json`
- that shortlist spans early, midgame, late, endgame, and one mixed
  valid/invalid-slot public edge case
- the next Stream D work should build invariants on top of that subset rather than
  keep mining the full archive blindly

Unlocks:
- safer future roundtrip invariants
- less risk when later widening SNES-side planner assumptions

### Stream E — Inventory Merge Design

Objective:
- turn the current crosswalk success into the next realistic implementation target.

Primary inputs:
- [crosswalk.py](/home/auro/code/chrono_trigger_transfer/src/saveconv/games/chrono_trigger/crosswalk.py)
- [phase2-conversion/inventory-conversion.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/phase2-conversion/inventory-conversion.md)
- [ds-item-id-analysis.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/ds-item-id-analysis.md)
- current inventory planner and tests

Repo-facing file targets:
- [docs/implementation/implementation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/implementation-plan.md)
- [docs/implementation/open-questions-and-experiments.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/open-questions-and-experiments.md)
- possibly a new focused design note if the merge rules are non-trivial

Expected outputs:
- explicit template-aware DS inventory merge design
- boundary between:
  - crosswalk correctness
  - DS inventory layout correctness
  - merge/write safety

Current status:
- the design target now exists in
  [inventory-merge-design.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/inventory-merge-design.md)
- the deterministic merge helper now exists in code, and the default migration
  profile owns the six DS inventory category arrays when a decoded
  target template inventory is available
- the next implementation step should validate and productize that boundary,
  not revisit the item-ID crosswalk itself

Unlocks:
- the strongest likely next write-surface expansion after CT-011 / CT-012 flatten

## Pass 2: Pick The Next Implementation Branch

Pass 2 starts only after Pass 1 produces a stable evidence summary.

## Current product branch: Playable migration

The current evidence says the biggest user-facing gap is not player-state
transfer. It is progression compatibility.

That means the immediate next branch should focus on:

- progression-band-aware SNES↔DS source/template modeling
- safe-spawn semantics and coarse progression ownership
- compatibility scoring between SNES source slots and DS templates
- end-to-end validation of “playable but template-dependent” DS outputs

The working local evidence note for that effort is:

- `local-data/agent-ingest/claude-findings/ct-012-progression-bands.md`

The first tracked DS template pool for that branch now exists in:

- [data/ds_template_catalog.json](/home/auro/code/chrono_trigger_transfer/data/ds_template_catalog.json)
- [docs/implementation/template-catalog.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/template-catalog.md)

This branch should precede any broader story/event ownership push unless new
controlled fixtures arrive.

### Branch 1 — Inventory Write Enablement

Choose this if:
- the merge design is clear,
- CT-011 / CT-012 are not yielding much more value from the current corpus,
- and the team wants the next meaningful feature expansion.

Roadmap impact:
- likely highest user-visible value after the current default migration surface

### Branch 2 — Reverse-Direction Scaffolding

Choose this if:
- architecture maturity is the next priority,
- and we want to open `CT-013` / `CT-014` without pretending DS semantics are solved.

Roadmap impact:
- better future-proofing
- less immediate user-visible gain than inventory

### Branch 3 — Platform / Product Polish

Choose this if:
- the main goal is to make the current converter easier to use and trust
- rather than expanding field ownership immediately

Typical targets:
- operator examples
- fixture-driven example reports
- clearer default-migration vs legacy-profile posture in CLI/docs
- roundtrip invariant framing

## Work Buckets

### Do Now

- archive exploitation
- CT-011 validation closure
- CT-012 validation closure
- SNES public-fixture hardening
- inventory write-surface validation and productization

### Do After Archive Audit

- any additional read-side promotions that survive the fuller audit
- one selected pass-2 implementation branch

### Blocked On New Fixtures

- DS MP ownership if no stronger candidate emerges
- DS EXP ownership if the current corpus remains too divergent
- era/world write ownership if the `474 -> {2,3}` conflict remains
- story/event write ownership
- Steam save integration unless the decrypted inner layout, `common.bin`, and
  any live `key.save_%02d` behavior are closed well enough for safe tooling

## Recommended Execution Order

1. Archive exploitation note and artifact disposition
2. CT-011 closure attempt
3. CT-012 closure attempt
4. SNES corpus hardening
5. Inventory merge design
6. choose one pass-2 branch

## Success Condition

The next planning turn should begin from:
- committed repo truth,
- the normalized local archive,
- explicit closure notes for what the current corpus can and cannot prove,
- and one deliberately chosen next implementation branch.

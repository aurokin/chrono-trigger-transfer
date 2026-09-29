# Documentation Index

## Start here

- [README](../README.md): current capabilities, limitations, and commands.
- [Implementation plan](implementation/implementation-plan.md): active round-trip
  acceptance target and architectural boundaries.
- [Task board](../plans/task-board.yaml): completed work and remaining gates.
- [Campaign work plan](../plans/campaign-transport.md): achievable next blocks,
  per-transition acceptance and completion boundaries.
- [Campaign evidence map](../data/campaign_progression_map.json): supported
  families, archive hints and proposed later experiments; not write permission.
- [Mapping matrix](overview/mapping-matrix.md): current field ownership and unknowns.
- [Conversion strategy](overview/conversion-strategy.md): template patching and
  mapping policy; use the mapping matrix for the current implementation boundary.

## Operating and implementation contracts

- [Operator guide](implementation/operator-guide.md)
- [Mismatch policy](implementation/mismatch-policy.md)
- [Test plan](implementation/test-plan.md)
- [Partial round-trip invariants](implementation/roundtrip-invariants.md)
- [Fixture provenance](implementation/fixture-provenance.md)
- [Inventory merge design](implementation/inventory-merge-design.md)
- [Reverse representability](implementation/reverse-representability.md)
- [Template catalog](implementation/template-catalog.md)
- [IR schema](../schemas/chrono-trigger-ir.schema.json)
- [Conversion-plan schema](../schemas/conversion-plan.schema.json)

Reports expose `outcome_summary` for transferred, preserved, and blocked state.
Lower-level planner arrays explain individual decisions. Compatibility and parser
validation results do not establish that gameplay has been tested.

## Evidence and runtime validation

- [Converted gameplay validation](implementation/converted-gameplay-validation.md):
  bounded Cathedral checkpoint experiment, observed stages, and remaining checks.
- [Character fidelity validation](implementation/character-fidelity-validation.md):
  current EXP, level-growth, base/effective HP, combat stats, and inventory evidence.
- [Character behavior matrix](../data/character_behavior_matrix.json): eleven
  planned effect and progression families, qualified existing evidence, native
  prerequisites and measurable converted acceptance gates.
- [Early-party runtime validation](implementation/early-party-runtime-validation.md):
  converted Cyclone/Aura/Aura Whirl learning and use, native sword controls,
  saved weapon exchanges and actual game-written return trips.
- [Permanent strength boost validation](implementation/character-boost-validation.md):
  ordinary item consumption, native sibling controls, weapon recomputation,
  growth through levels 3/4, both actual return trips and 32 save/reload pairs.
- [Name-codec validation](implementation/name-codec-validation.md): blank-name
  dialogue failures, platform-specific encoding and corrected runtime gates.

- [Runtime mapping corrections](implementation/runtime-mapping-corrections.md):
  current HP/MP/level, accuracy/evasion, and equipment evidence.
- [Runtime validation](implementation/retroarch-runtime-validation.md): isolated
  control, qualified frame stepping and status-counter limitations.
- [Reproducible reload checks](implementation/runtime-reload-validation.md):
  common SNES/DS checker for hashed saves, captured regions and exact exceptions.
- [Reload regression results](../data/runtime_reload_validation.json): five
  historical cases, 36 regions; offline evidence reproduction only.
- [Real-save validation](implementation/real-save-validation.md)
- [Historical status-block validation](implementation/status-block-validation.md):
  superseded interpretations retained for provenance.
- [Cathedral checkpoint validation](implementation/cathedral-checkpoint-validation.md):
  guarded profile round trip through original pre-event DS and SNES templates.
- [Repeated inventory transport validation](implementation/repeatable-transport-validation.md):
  earned/purchased items, normal consumption, and repeat-transfer persistence.
- [Rescue progression evidence](implementation/rescue-progression-evidence.md):
  opt-in post-farewell rescue profiles, independent DS control, and bounded ownership.
- [Rescue transport validation](../data/rescue_transport_validation.json):
  11 offline cases, immediate save/reload and castle/Marle/battle acceptance in both
  directions, including completed converted Cathedral revisits.
- [Fair and trial history](implementation/fair-history-validation.md):
  shared resource read mappings, independently traced jury rules, and remaining
  native-control and transport gates.
- [Native fair controls](../data/fair_history_native_controls.json): deliberate
  Pendant-order histories, ordinary saves and bounded exact reload comparisons.
- [Expanded native fair controls](../data/fair_milestone_native_controls.json):
  fair choices, currency and Telepod departure into 600 AD, with qualified
  controller input and separate save/reload comparisons.
- [Early campaign native controls](../data/early_arc_native_controls.json):
  native campaign checkpoints and contrasting fair choices, with normal saves
  and fresh-process reload comparisons.
- [Native trial and prison controls](../data/native_trial_controls.json): actual
  choices, individual juror votes, parcel inventory deltas and repeat checks.
- [Bounded cat/candy transport](implementation/cat-candy-transport-validation.md):
  exact-reference ownership and completed native/converted trial and parcel routes.
- [Household update audit](../data/household_fair_update_evidence.json):
  shared fair-map and prize-reward arithmetic, interpreter widths and bounded inputs;
  qualified map-entry clearing and remaining native household acceptance.
- [Silver Points and household contract](implementation/silver-points-transport-validation.md):
  native currency caps, guarded conversion in both directions, a game-written
  return, scene-cache hazards and story-dependent household exclusions.
- [Native currency controls](../data/fair_resources_native_controls.json):
  settled cap, extra award, exchange, ordinary save and fresh-reload evidence.
- [Native household controls](../data/fair_household_native_controls.json):
  first/repeat prizes, household consumers, paired food-cap/extra-award reloads
  and separately bounded population attempts.
- [Native early-party learning](../data/early_party_learning_controls.json):
  original ordinary learning/use controls with fresh pre/post reloads.
- [Native equipment controls](../data/early_party_equipment_controls.json):
  ordinary purchase/equip accounting and later checkpoint retention.
- [Aura Whirl learning callers](../data/aura_whirl_learning_evidence.json):
  bounded post-battle participant and learned-bit paths in both games.
- [Aura Whirl SNES use audit](../data/aura_whirl_snes_use_evidence.json):
  menu membership, partner checks, queued action and per-participant MP costs.
- [Aura Whirl DS use audit](../data/aura_whirl_use_evidence.json):
  current-battle menu membership, MP checks and separate participant deductions.
- [Isolated runtime build qualification](../data/runtime_control_reliability_evidence.json):
  rejected pacing experiments and the corrected fast-forward-OFF frontend;
  original intermittent-stall prevention remains unverified.
- [Post-Marle metadata bindings](../data/post_marle_metadata_bindings.json):
  serializer/loader bindings for all fifteen retained DS differences.
- [Post-Marle metadata meanings](../data/post_marle_metadata_semantics.json):
  bounded battle RNG-index and music-request paths.
- [Post-Marle minimap evidence](../data/post_marle_minimap_evidence.json):
  two retained bytes are forest minimap discovery masks.
- [Post-Marle world-coordinate evidence](../data/post_marle_world_coordinate_evidence.json):
  a saved world-Y working copy with qualified timing.
- [Post-Marle history bitsets](../data/post_marle_history_bitsets.json):
  music-request history and battle-produced encyclopedia registration. The seven
  remaining unexplained differences belong to saved script locals; no transport
  ownership follows from these audits.
- [Native Marle checkpoint comparison](../data/native_marle_checkpoint_audit.json):
  independently played rescue/recovery saves, retained history and exact
  fingerprint comparisons under unchanged masks.
- [Trial and prison dependency audit](../data/trial_prison_evidence.json):
  cross-map replay phases, household side effects and jury-dependent rewards;
  static evidence complemented by the separate native trial controls above.
- [Post-Marle boundary audit](../data/post_marle_checkpoint_audit.json):
  observed counter/party change, retained metadata and trial-history blockers.
- [Progress validation](implementation/progress-validation.md)
- [Archive corpus summary](implementation/archive-corpus-summary.md)
- [Historical MP archive pass](implementation/status-mp-archive-pass.md)
- [Historical EXP archive pass](implementation/status-exp-archive-pass.md)
- [Controlled map/story fixture](implementation/progress-map-vs-story-controlled-fixture.md)
- [Map/story archive pass](implementation/progress-map-vs-story-archive-pass.md)
- [Open questions and experiments](implementation/open-questions-and-experiments.md)

## Research and format references

- [Research overview](research/README.md)
- [DS ROM analysis](research/nds-rom-analysis.md)
- [SNES ROM cross-reference](research/snes-rom-cross-ref.md)
- [Statistical corpus](research/statistical-corpus.md)
- [Action Replay codes](research/action-replay-codes.md)
- [DS runtime RAM crosswalk](research/ds-runtime-ram-crosswalk.md)
- [DS/Steam gate alignment](research/ds-steam-gate-alignment.md)
- [Steam save decryption](research/steam-save-decryption/README.md)
- [Research summary](reference/research-summary.md)
- [SNES file format](reference/file-format-snes.md)
- [DS file format](reference/file-format-ds.md)
- [Canonical IR](reference/canonical-ir.md)
- [Encoding and pseudocode appendices](appendices/)
- [Machine-readable mappings and models](../data/)

Research hypotheses are not write authorization. Check source provenance and
controlled-fixture evidence before promoting a field to a capability profile.

## Research methods and deferred work

- [Controlled research methods](implementation/reverse-engineering-plan.md)
- [Field-family evidence scoreboard](implementation/reverse-engineering-scoreboard.md)
- [Historical non-manual research pass](implementation/non-manual-research-pass.md)
- [Steam decryption research plan](research/steam-save-decryption/plan.md)
- [Scope and goals](overview/scope-and-goals.md)
- [Deferred extensions](future/phases-and-architecture.md)

Duplicate phase plans and the second architecture task board were removed.
Their implemented contracts remain in the operator guide, mapping matrix,
implementation plan, and active task board; unique evidence and experiment
methods remain in the research notes. Multi-game expansion stays deferred.

# Evidence guide

[Current status](../overview/project-status.md) summarizes acceptance;
[this catalog](#character-behavior-and-learning) leads to the supporting detail.
Use the [roadmap](../overview/roadmap.md) for future priority, not the next-step
sections of a dated experiment.

## How to read the records

| Evidence | What it establishes | What it does not establish |
|---|---|---|
| Code tests and schemas | Declared software contracts and rejection/preservation behavior | Native game interpretation |
| ROM/script traces | Bounded producers, consumers and semantics on inspected versions | Successful converted gameplay |
| Offline conversion/reload checks | Reproducible hashed inputs and byte comparisons | Capture origin, process freshness or actions being played |
| Native controls | Ordinary game behavior on recorded histories | Converted behavior |
| Converted continuations and actual returns | Observed behavior and save/reload on the recorded route | Arbitrary saves, versions, characters or campaign coverage |

Reports retain failed attempts and qualifications. Older status/MP/EXP hypotheses
are superseded by character/runtime evidence; their historical measurements are
kept for provenance. A saved hash identifies the captured revision or immutable
local snapshot, not a promise that a linked living Markdown page never changes.
Raw payloads stay under ignored `local-data/`; machine-readable records in `data/`
contain the publishable map and expectations.


## Character behavior and learning

- [Converted gameplay validation](converted-gameplay-validation.md):
  historical Cathedral experiment, completed bounded stages and manual-fixture limitations.
- [Character fidelity validation](character-fidelity-validation.md):
  current EXP, level-growth, base/effective HP, combat stats, and inventory evidence.
- [Character behavior matrix](../../data/character_behavior_matrix.json): eleven
  planned effect and progression families, qualified existing evidence, native
  prerequisites and measurable converted acceptance gates.
- [Early-party runtime validation](early-party-runtime-validation.md):
  converted Cyclone/Aura/Aura Whirl learning and use, native sword controls,
  saved weapon exchanges and actual game-written return trips.
- [Permanent strength boost validation](character-boost-validation.md):
  ordinary item consumption, native sibling controls, weapon recomputation,
  growth through levels 3/4, both actual return trips and 32 save/reload pairs.
- [Sidecar round trip](sidecar-roundtrip-validation.md): played DS → SNES → DS
  loop restoring native full-width names from a bound sidecar, with negative controls.
- [Lucca growth and armor exchange](lucca-growth-armor-validation.md):
  purchased spare, two-character armor exchange and swap back, Lucca level 3 → 4,
  both direct routes and both actual returns, with a recorded failed prediction.
- [Knocked-out member and level 7](ko-growth-validation.md): a member KO'd at
  battle end gains no EXP/TP and is saved at 1 HP on both platforms; all three
  members reach level 7 on every route.
- [2300 A.D. arrival](future-arrival-validation.md): first converted play past
  the prison escape; player state follows the source while story, events and
  location stay with the template, so returns revert continuation events.
- [Power Tab under a Power Glove](stat-item-validation.md): an unused stat item
  consumed after conversion on a character wearing a strength accessory; the
  SNES use check reads base power, the DS check effective power.
- [Six-switch chain](switch-chain-validation.md): six consecutive platform
  switches of game-written saves with play on every leg; player state never
  drifts, while events and location revert to each template.
- [DS-first six-switch chain](ds-switch-chain-validation.md): six switches
  starting on DS; the sidecar restores full-width names on every return hop and
  player state never drifts.
- [Nine-hop story chain](story-chain-validation.md): one SNES-first family carries
  the recorded story boundaries from the 2300 A.D. arrival through Zombor.
  Immutable normal saves link the hops; isolated receiving checks, failed
  attempts and limits on exact input replay remain explicit.
- [Native Marle Silver Earring observation](native-marle-silver-observation.md):
  second-wearer equip/healing cycles on native controls, both direct conversions
  and both actual game-written returns, each normally saved and freshly reloaded.
  Original failures are retained; growth, Gold Earring and caps remain open.
- [Silver Earring HP accessory](hp-accessory-validation.md): native Silver
  Earring controls on both platforms, both direct conversions and both actual
  returns, separating base, effective and current HP through equip, healing,
  removal clamping and growth.
- [Native DS campaign](native-campaign-ds.md): ordinary play from the prison to
  the Denadoro Silver Earring with frozen, freshly reloaded saves at all seven
  story boundaries.
- [Native SNES campaign](native-campaign-snes.md): ordinary play from the prison
  to the Denadoro Silver Earring with a frozen, freshly reloaded save at each of
  seven story boundaries.
- [Native SNES Bent Hilt](native-bent-hilt-snes-validation.md): `66 → 69` award, world save/fresh reload, Frog no-repeat and unsaved world return, with retained harness and visual-protocol qualifications.
- [Native SNES Melchior examination](native-melchior-examination-snes-validation.md): observed `69 → 6C`, game-written world Save34 and fresh-process reload with ten persisted regions exact. Runtime locals remain separate; DS, no-repeat, repair and converted consumers are unverified.
- [Native DS Hilt revisit](native-hilt-postvisit-ds-validation.md), [native DS Melchior examination](native-melchior-examination-ds-validation.md) and [DS post-load](native-melchior-postload-ds-validation.md): DS world Save33/Save34/Save35 with fresh reloads, reaching story `6F`.
- [Native SNES prehistory and Ayla](native-prehistory-ayla-snes-validation.md): SNES world saves Save38–Save41 at story `78`–`7B` with strict fresh reloads. These are corpus inputs (M2), not conversion ownership.
- [Native Tata controls](native-tata-validation.md): independent SNES and DS
  `5A` → `5D` scene chains, world saves and fresh reloads, with chest/Gauntlet
  flags unchanged. These native controls grant no conversion ownership.
- [Tata actual returns](story-tata-transport-validation.md) and the story
  crossing and history records below were made under the per-step story profiles
  retired on October 17, 2026; they stand as history. Tata: both sidecar-backed
  orders at the exact `5A → 5D` tail, with normal saves, all mapped reload regions
  and three reachable consumers. Original `086`, audio and later progression
  remain unverified; raw512 and learned-tech guards are reported separately.
- [Story crossing stage 2b](story-crossing-2b-validation.md): Robo's join
  carried across platforms in both directions, with in-game party, battle,
  swap and play-on checks.
- [Story crossing stage 3b](story-crossing-3b-validation.md): the Factory and
  R-Series stretch from Robo's join to the End of Time, completing story
  transport from the 2300 A.D. arrival to Zombor.
- [Story crossing stage 2e](story-crossing-2e-validation.md): the End of Time
  save point linked to Medina and Heckran world saves in both directions.
- [Story crossing stage 3a](story-crossing-3a-validation.md): Spekkio's grant
  carried across platforms at the End of Time save point, with magic cast in
  battle on both receiving platforms.
- [Story crossing stage 2d](story-crossing-2d-validation.md): story progress
  from Medina through Heckran's Cave, with native step-0 recordings and three
  legs.
- [Story crossing stage 2c](story-crossing-2c-validation.md): story progress
  from Heckran through Zombor across the era change, with era checks; one
  direction of the Zombor step is blocked.
- [Story crossing stage 2a](story-crossing-validation.md): story progress
  through the Bike Key boundary carried across platforms in both directions,
  with in-game checks and 13 rejected controls.
- [Story history stage 1a](story-history-validation.md): chest and NPC-flag
  history carried across a switch and back in both directions, with no second
  pickup and all ten negative controls rejected.
- [Slash use after conversion](tech-use-validation.md): a learned but unused
  damage technique used in battle on every route, with declared MP cost and
  damage.
- [Power Glove accessory exchange](accessory-effect-validation.md): a
  chest-acquired accessory moved between Crono and Marle on every route, with
  recomputed stats; no accessory is sold on SNES.
- [Marle growth and first technique](marle-growth-validation.md): Marle level
  5 → 6 with Aura and Aura Whirl on every route. It confirms that the saved EXP
  countdown, not total EXP, decides a level, and that a learning battle deducts
  its TP award twice.
- [Name-codec validation](name-codec-validation.md): blank-name
  dialogue failures, platform-specific encoding and corrected runtime gates.

## Runtime methods and foundational checks

- [Live world-exit routing](live-world-navigation-validation.md): current native flags and exact selected matcher, exercised on preserved SNES/DS USA world `1F1` saves. Other DS worlds and unvisited-world lookahead remain limited; this adds no save ownership.

- [Runtime mapping corrections](runtime-mapping-corrections.md):
  current HP/MP/level, accuracy/evasion, and equipment evidence.
- [Runtime validation](retroarch-runtime-validation.md): isolated
  control, qualified frame stepping and status-counter limitations.
- [Reproducible reload checks](runtime-reload-validation.md):
  common SNES/DS checker for hashed saves, captured regions and exact exceptions.
- [Reload regression results](../../data/runtime_reload_validation.json): five
  historical cases, 36 regions; offline evidence reproduction only.
- [Real-save validation](real-save-validation.md)
- [Historical status-block validation](status-block-validation.md):
  superseded interpretations retained for provenance.
## Checkpoints, inventory and retained history

- [Cathedral checkpoint validation](cathedral-checkpoint-validation.md):
  guarded profile round trip through original pre-event DS and SNES templates.
- [Repeated inventory transport validation](repeatable-transport-validation.md):
  earned/purchased items, normal consumption, and repeat-transfer persistence.
- [Rescue progression evidence](rescue-progression-evidence.md):
  opt-in post-farewell rescue profiles, independent DS control, and bounded ownership.
- [Rescue transport validation](../../data/rescue_transport_validation.json):
  11 offline cases, immediate save/reload and castle/Marle/battle acceptance in both
  directions, including completed converted Cathedral revisits.
- [Fair and trial history](fair-history-validation.md):
  shared resource read mappings, independently traced jury rules, and remaining
  native-control and transport gates.
- [Native fair controls](../../data/fair_history_native_controls.json): deliberate
  Pendant-order histories, ordinary saves and bounded exact reload comparisons.
- [Expanded native fair controls](../../data/fair_milestone_native_controls.json):
  fair choices, currency and Telepod departure into 600 AD, with qualified
  controller input and separate save/reload comparisons.
- [Early campaign native controls](../../data/early_arc_native_controls.json):
  native campaign checkpoints and contrasting fair choices, with normal saves
  and fresh-process reload comparisons.
- [Native trial and prison controls](../../data/native_trial_controls.json): actual
  choices, individual juror votes, parcel inventory deltas and repeat checks.
- [Bounded cat/candy transport](cat-candy-transport-validation.md):
  exact-reference ownership and completed native/converted trial and parcel routes,
  including actual returns in both orders.
- [Household update audit](../../data/household_fair_update_evidence.json):
  shared fair-map and prize-reward arithmetic, interpreter widths and bounded inputs;
  qualified map-entry clearing and remaining native household acceptance.
- [Silver Points and household contract](silver-points-transport-validation.md):
  native currency caps, guarded conversion and actual game-written
  returns in both platform orders, scene-cache hazards and story-dependent household exclusions.
- [Native currency controls](../../data/fair_resources_native_controls.json):
  settled cap, extra award, exchange, ordinary save and fresh-reload evidence.
- [Native household controls](../../data/fair_household_native_controls.json):
  first/repeat prizes, household consumers, paired food-cap/extra-award reloads
  and separately bounded population attempts.
- [Household native pairing](household-native-pairing-validation.md): SNES
  first cat and first gate-enabled update, DS count 1 → 2, 20 gate-enabled
  updates matching the formula, the shared random table and its map-load reseed.
- [Household extension](household-extension-validation.md): native count 3,
  threshold-10 growth, the empty bowl and cat loss on both platforms; 82 updates
  predicted at the reseed frame, and the 60-step reseed clock.
- [Household transport](household-transport-validation.md): converted food-cap
  and won-cat households in both directions, fair-entry updates, a repeat prize
  and actual game-written returns.
- [Native early-party learning](../../data/early_party_learning_controls.json):
  original ordinary learning/use controls with fresh pre/post reloads.
- [Native equipment controls](../../data/early_party_equipment_controls.json):
  ordinary purchase/equip accounting and later checkpoint retention.
- [Aura Whirl learning callers](../../data/aura_whirl_learning_evidence.json):
  bounded post-battle participant and learned-bit paths in both games.
- [Aura Whirl SNES use audit](../../data/aura_whirl_snes_use_evidence.json):
  menu membership, partner checks, queued action and per-participant MP costs.
- [Aura Whirl DS use audit](../../data/aura_whirl_use_evidence.json):
  current-battle menu membership, MP checks and separate participant deductions.
- [Isolated runtime build qualification](../../data/runtime_control_reliability_evidence.json):
  rejected pacing experiments and the corrected fast-forward-OFF frontend;
  original intermittent-stall prevention remains unverified.
- [Runtime harness qualification](../../data/runtime_harness_qualification.json):
  shell-driven sessions on both platforms; control, isolation, freeze and
  fresh-reload mechanics only. See the [runbook](runtime-harness.md).
- [Post-Marle metadata bindings](../../data/post_marle_metadata_bindings.json):
  serializer/loader bindings for all fifteen retained DS differences.
- [Post-Marle metadata meanings](../../data/post_marle_metadata_semantics.json):
  bounded battle RNG-index and music-request paths.
- [Post-Marle minimap evidence](../../data/post_marle_minimap_evidence.json):
  two retained bytes are forest minimap discovery masks.
- [Post-Marle world-coordinate evidence](../../data/post_marle_world_coordinate_evidence.json):
  a saved world-Y working copy with qualified timing.
- [Post-Marle history bitsets](../../data/post_marle_history_bitsets.json):
  music-request history and battle-produced encyclopedia registration. The seven
  remaining unexplained differences belong to saved script locals; no transport
  ownership follows from these audits.
- [Native Marle checkpoint comparison](../../data/native_marle_checkpoint_audit.json):
  independently played rescue/recovery saves, retained history and exact
  fingerprint comparisons under unchanged masks.
- [Trial and prison dependency audit](../../data/trial_prison_evidence.json):
  cross-map replay phases, household side effects and jury-dependent rewards;
  static evidence complemented by the separate native trial controls above.
- [Post-Marle boundary audit](../../data/post_marle_checkpoint_audit.json):
  observed counter/party change, retained metadata and trial-history blockers.
## Progression and historical archive analysis

- [Progress validation](progress-validation.md)
- [Archive corpus summary](archive-corpus-summary.md)
- [Historical MP archive pass](status-mp-archive-pass.md)
- [Historical EXP archive pass](status-exp-archive-pass.md)
- [Controlled map/story fixture](progress-map-vs-story-controlled-fixture.md)
- [Map/story archive pass](progress-map-vs-story-archive-pass.md)
- [Open questions and experiments](open-questions-and-experiments.md)

## Completed work protocols

These preserve the experiment design and execution history. They are not active
instructions to repeat the work or launch runtimes.

- [Repeated inventory](../../plans/archive/repeatable-transport.md)
- [Rescue](../../plans/archive/rescue-transport.md)
- [Early party](../../plans/archive/early-party-transport.md)
- [Permanent strength](../../plans/archive/character-boost-transport.md)

The [research guide](../research/README.md) covers ROM/corpus investigations and
deferred Steam work. [Fixture provenance](fixture-provenance.md) describes local
inputs; [testing](test-plan.md) describes software and runtime acceptance gates.

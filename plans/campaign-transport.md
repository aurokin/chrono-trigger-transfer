# Campaign transport work plan

Updated September 29, 2026. Target the inspected US SNES and DS versions first.
The goal is shared-campaign continuation with explicit handling of differences,
not lossless representation of DS-exclusive content on SNES.

## Acceptance blocks

| Block | Deliverable | Acceptance | Task |
|---|---|---|---|
| Reproducible reload checks — complete | One offline runner for both formats | Frozen captures reproduce; changed payloads, unexpected differences and stale exceptions fail | CT-019 |
| Campaign evidence map — complete | Separate supported checkpoints, archive hints and proposed research boundaries | Each proposed boundary names evidence, missing proof and its next experiment | CT-020 |
| Retained fair history — partial | Explicit ownership or rejection for choices and resources consumed by the trial | Independent traces, contrasting native controls, coupled writes and converted gameplay | CT-021 |
| First return through time — complete for recorded families | A coherent post-Marle/return-to-present boundary | Native controls, immediate converted reloads, return travel, trial and prison acceptance | CT-022 |
| Character behavior matrix | Close equipment, growth and technique families | Native and converted outcomes agree through subsequent normal save/reload | CT-023 |
| Complexity gate — complete | Separate report, adapter and planner responsibilities | Xenon absolute C, module B and average A gate passes and runs in CI | CT-025 |
| Independent limited release | Reproduce advertised scenarios on independent saves | Supported versions and exclusions are explicit; conversion/gameplay/reload reports are reproducible | CT-024 |

CT-011 and CT-012 remain umbrella fidelity work. Completing these blocks does
not automatically complete either umbrella. The
[campaign map](../data/campaign_progression_map.json) records later research
packages; its arc labels are not runtime classifiers or write permissions.

The [early-party converted behavior block](early-party-transport.md) is complete
with recorded qualifications: Cyclone/Aura/Aura Whirl learning and use, bounded
weapon accounting, 34 normal-save/fresh-reload pairs, and four actual game-written
return legs. Broader character behavior families remain open.

The [permanent boost and growth block](character-boost-transport.md) is complete
for one low-stat strength item on Crono: native boosted/unboosted controls,
equipment recomputation, levels 3/4, both direct conversions, both actual
game-written returns and 32 normal-save/fresh-reload pairs. Other stat items,
accessories, caps and characters remain open. Check in before another block.

## Completed block: native and converted early campaign through prison

The independent SNES and DS histories now cover rescue, Frog's farewell, Marle
recovery, return to 1000 AD and all seven trial votes. Normal saves and fresh
processes establish available checkpoint boundaries. The native SNES parcel
awards three Ether after one guilty vote; native DS awards one Ether after three
guilty votes. Both retain the award and deny a repeat after fresh reload.
Both converted continuations and the actual game-written round trip are complete.
The [native trial record](../data/native_trial_controls.json) and
[cat/candy validation](../docs/implementation/cat-candy-transport-validation.md)
are the detailed acceptance records, including the DS theft-choice qualification.

The accepted opt-in capability is a same-stage exchange at post-Marle world `(35,26)`.
It owns only event `54&03` (both cat-history bits) and `55&30` (candy complaint
and its testimony-flow latch). Four exact native/game-written references bind
all other retained state under unchanged fingerprints. Source-exact ordinary
inventory and complete confirmed player-state transfer are required; reported
losses reject the conversion. This is separate from checkpoint advancement.

Completed runtime routes:

1. Two contrasting native trial/parcel controls — complete.
2. Native DS history → converted SNES: immediate normal save/fresh reload,
   return to 1000 AD, all seven votes, first parcel and repeat denial after reload.
3. Native SNES history → converted DS: the same boundaries and observations.
4. Actual game-written converted DS → SNES: independently continue the reverse
   result through those boundaries. An independent native reverse source cannot
   substitute for this ancestry check.

Observed imported outcomes are three guilty votes/+1 Ether on SNES and one
guilty vote/+3 Ether on DS; the actual round trip restores the original SNES
outcome. Quantities, collection flags, keys and incidental consumption/rewards
are recorded. Fresh reloads retain awards; repeated parcel attempts give nothing.
Gameplay exposed two blank-name dialogue defects, now fixed and rechecked in
the affected scenes. Failed earlier runs remain diagnostic evidence. Checksums
and offline comparisons alone did not reveal those failures.

## Evidence supporting this block

- [Native checkpoint controls](../data/early_arc_native_controls.json) and the
  [reload results](../data/early_arc_reload_validation.json) recover the missing
  DS 600 AD save, continue both campaign routes, and preserve exact observed
  differences. DS opaque character bytes, Hall locals and tertiary location
  changes remain explicit exceptions, never new normalization masks.
- [Matched Marle controls](../data/native_marle_checkpoint_audit.json) show six
  retained changes on SNES and ten on DS. Both full event buffers change only
  the story counter; DS also changes three script locals and music history.
  These observations do not authorize rescue-to-Marle progression writes.
- [Fair-history evidence](../docs/implementation/fair-history-validation.md)
  covers Pendant orders, lunch, Gato/exchange, contrasting cat/candy histories,
  absent-then-returned cat order and Telepod departure. Silver Points and Cat
  Food reads are confirmed. Defaults preserve both; separate guarded Silver
  Points profiles now have converted spending and return acceptance. Cat Food
  remains target-preserved.
- [Household evidence](../data/household_fair_update_evidence.json) establishes
  bounded arithmetic and map-entry local clearing, with DS callback/resume
  qualifications. Later [native controls](../data/fair_household_native_controls.json)
  complete paired food-cap/extra-award reloads and one DS population increase.
  Broader household and indirect story acceptance remain open.
- [Historical post-Marle metadata](../data/post_marle_metadata_semantics.json),
  [minimap](../data/post_marle_minimap_evidence.json),
  [world coordinates](../data/post_marle_world_coordinate_evidence.json) and
  [history bitsets](../data/post_marle_history_bitsets.json) explain eight of
  fifteen retained differences. Seven script locals and the separate opaque
  `D59` remain unresolved. The historical interval includes converted ancestry
  and later travel/battles; it is not an isolated Marle experiment.
- [Frontend qualification](../data/runtime_control_reliability_evidence.json)
  supports the isolated command-enabled build with corrected step countdown,
  explicit VRR pacing, start-paused and fast-forward off. Minimized/occluded
  operation, fast-forward on and prevention of historical stalls remain unproven.

The reload runner checks frozen bytes offline. Process records and gameplay
observations establish separate facts; the runner does not operate an emulator
or authenticate capture origin. Raw payloads remain ignored under
`local-data/runtime-probe/early-arc-20260928/`.

## Partial block: fair resources and household dependencies

Continue CT-021 from the independent native fair saves. The earlier single-Gato
controls established ordinary awards. The later currency package now reaches
200 on both platforms, confirms an extra capped award and spending, and passes
both direct converted continuations plus actual game-written returns in both
platform orders. The separate Silver Points profile preserves trial choices and
household state; see the [acceptance record](../docs/implementation/silver-points-transport-validation.md).
The complete block requires:

1. Native Silver Point accumulation through 200 on both platforms, another
   award at the limit, spending from the limit, and normal saves/fresh reloads.
2. First and repeat Bekkler prize observations, Cat Food capacity, and ordinary
   household transitions with complete event, inventory and resource captures.
3. Static caller and consumer traces that distinguish prize eligibility,
   population/feeding updates, and trial-flashback effects from arithmetic alone.
4. A reviewed ownership decision. Any new profile must reject unproved history
   combinations, transfer complete player state, and pass both converted
   continuations plus an actual game-written reverse leg. Native cap observations
   alone do not authorize writes.

Run each platform in a separate owned runtime using ordinary controller input
and saves. Keep existing frozen evidence intact; new payloads belong under
`local-data/runtime-probe/fair-resources-20260928/`. Record failed attempts,
incidental battles, healing, prize costs and random household changes explicitly.

The main uncertainty is whether a useful resource boundary can stay independent
of household progression. The reviewed Silver Points boundary does; Cat Food,
count and prizes remain preserved because clone-key, trial-replay and ending
dependencies are unresolved. Native food-cap controls use the pre-cat-prize
branch, where exterior entry skips household updates; first/repeat 80-point
prizes and actual household updates are measured on a separate saved branch.
Both clean food-cap branches now pass the `192 → 200` award, an extra successful
award at 200, and separate normal saves/fresh reloads. Their complete funding
ledgers and unchanged unrelated prize state have independent checks. Remaining
household acceptance concerns population and indirect story dependencies;
native capacity alone no longer blocks that assessment.

## Subsequent acceptance blocks

1. Select the next campaign boundary using the campaign map. Establish native
   party/key/location/event dependencies before proposing progression writes;
   post-Marle same-stage acceptance does not supply that contract.
2. Broaden character behavior across meaningful equipment effects, later growth
   and technique boundaries, with independent native and converted outcomes.
3. Reproduce the advertised limited-release scenarios on independently obtained
   saves and publish their exact version, ancestry and exclusion requirements.

## Gate for every new progression family

Each experiment has an explicit starting state and stopping state. Record:

- Source/template versions, hashes, slots and ancestry, with independent native
  controls where needed to distinguish conversion artifacts from game behavior.
- Changed event, key, party and location state; unknown bytes remain bound or
  cause rejection.
- A complete coupled plan, declared writes only, valid selected checksum,
  untouched other slots and rejection of incompatible histories.
- Immediate normal save and fresh reload before transitions can repair caches,
  followed by relevant story, battle and pickup checks.
- An actual game-written forward result used for the reverse leg, accounting
  for ordinary item use, rewards and representability losses.

Split later packages into recruitment, key acquisition, vehicle or branch
experiments. Do not copy a whole event buffer to get through a milestone.

## Completion boundaries

A limited release may claim only its independently reproduced scenarios.
Shared-campaign completion needs repeated platform switches from the opening
through an ending, plus contrasting optional histories. NG+, alternative endings
and DS-exclusive systems are separate gates. A warning or sidecar recommendation
is not proof that a later return restores unrepresentable DS state.

The largest remaining uncertainty is whether story dependencies can share a
small set of verified rules or require many scene-specific cases. The campaign
experiments must answer that before a reliable completion date is possible.

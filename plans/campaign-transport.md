# Campaign transport work plan

Started September 27, 2026. Target the inspected US SNES and DS versions first.
The goal is shared-campaign continuation with explicit handling of differences,
not lossless representation of DS-exclusive content on SNES.

## Acceptance blocks

| Block | Deliverable | Acceptance | Task |
|---|---|---|---|
| Reproducible reload checks | One offline runner for both formats, using frozen saves and runtime captures | Existing rescue reloads reproduce; changed payloads, unexpected differences and stale exceptions fail | CT-019 |
| Campaign evidence map | Separate supported checkpoints, archive hints and proposed research boundaries | Every proposed boundary names evidence, missing proof and its next experiment; no location band is treated as a story stage | CT-020 |
| Retained fair history | Classify fair currency, fair choices and Telepod state before the trial consumes them | Independent producers/consumers in both games, contrasting normal-save controls, and explicit ownership or refusal for each relevant bit | CT-021 |
| First return through time | A coherent post-Marle/return-to-present boundary | Native controls, location/history and party/key coupling, then both converted continuation and immediate reload checks | CT-022 |
| Character behavior matrix | Close one equipment, growth or technique family per experiment | Native and converted outcomes agree, including subsequent normal save/reload; opaque exceptions stay explicit | CT-023 |
| Complexity gate — complete | Report, adapter and planner responsibilities separated without changing their contracts | Configured gate and full checks pass; complexity is enforced in CI | CT-025 |
| Independent limited release | Reproduce advertised scenarios on independent saves | Supported versions and exclusions are explicit; complete conversion/gameplay/reload reports are reproducible | CT-024 |

CT-011 and CT-012 remain umbrella fidelity work. Completing these blocks does
not automatically complete either umbrella. The campaign map in
[`data/campaign_progression_map.json`](../data/campaign_progression_map.json)
is the source of truth for later research packages. Its arc labels are proposed
work groupings, not new runtime classifiers or write permissions.

## Current iteration: CT-021

CT-019 and CT-020 are complete. The common offline runner reproduces five
historical rescue reload cases across 36 regions, and the campaign map records
proposed research packages without admitting new checkpoints. The
[post-Marle audit](../data/post_marle_checkpoint_audit.json) still retains 15
DS metadata differences and different location
histories. A [follow-up static audit](../data/post_marle_metadata_bindings.json)
now binds all fifteen to saved/runtime storage; seven belong to the persisted
local-variable buffer. A [consumer/producer follow-up](../data/post_marle_metadata_semantics.json)
identifies `D57` as a saved battle RNG-table index and `D58` as a byte participating
in music requests. The [minimap audit](../data/post_marle_minimap_evidence.json)
identifies `FD0/FD1` as separate discovery column masks for the 600 AD forest;
the historical interval includes later forest travel. The
[world-coordinate audit](../data/post_marle_world_coordinate_evidence.json)
binds `2054/2055` to a world-Y working copy, with update timing still qualified.
[History-bitset paths](../data/post_marle_history_bitsets.json) explain `20B6`
music-request history and `20FA` battle-produced encyclopedia registration.
Seven changed script-local bytes remain individually unresolved. The separate
event RNG state and opaque adjacent `D59` are not conflated with those findings.
This does not admit the checkpoint or normalize those bytes.

The [fair-history audit](../docs/implementation/fair-history-validation.md) now
independently identifies both platforms' Silver Points and Cat Food counters,
all seven direct juror predicates, and the Telepod state. Cat Food was
incorrectly described as DS-only. The SNES adapter now reads both resources,
and both planners explicitly preserve their target values because coherent
fair/household write ownership remains unresolved.

Native controls now cover both Pendant orders on SNES and DS.
Six native save/reload cases pass 53 exact regions, with character and location
coverage limits documented in the [control record](../data/fair_history_native_controls.json).
The historical DS location comparisons also now use the traced tuple mapping;
primary/secondary tuples match, while their uncaptured third tuples remain unclaimed.

The [expanded native controls](../data/fair_milestone_native_controls.json) cover
lunch, Gato rewards and point exchange on both platforms, positive versus absent
cat interactions, clean versus adverse candy waits, and Telepod departure into
600 AD. Paired event comparisons retain the deliberate choice differences;
arrival additionally exposed a bit difference with matching producers and
clearers in both ROMs; capture phase is a candidate explanation. These controls do not establish trial or
converted continuation acceptance.

The [trial/prison audit](../data/trial_prison_evidence.json) now traces replay
phases, the ordinary prison transition and jury-dependent Ether attempts on
both platforms. It corrects `57&04` to a special-sequence selector and identifies
household/RNG side effects during the attempted-sale replay. Parcel collection
also depends on `19B&80` and interaction routing. Native trial observations and
remaining indirect dependencies are still required.

The next acceptance steps are:

1. Add alternate cat orders, resource caps and Cat Food/household controls,
   keeping normal saves and fresh-process
   reload checks.
2. Observe actual trial behavior while accounting for answers made during the
   trial and the random juror. Validate the traced flashback side effects and
   prison reward guards, then close remaining indirect dependencies; event `55`
   alone is not a complete trial history.
3. Propose the smallest coherent ownership change, get independent boundary
   review, and verify converted continuation plus immediate save/reload in both
   directions before shipping or advertising trial transport.

The historical expanded reload record contains four cases: 38 exact regions and
one fixture-specific observed-difference region. Its DS canyon run stalled before
a final save; the early-campaign block below recovers departure from the prior
normal fair save and continues through rescue, return, trial and prison.
Freeze ordinary saves and fresh-process reloads at each available stopping point.
Record each juror's vote, trial answers, flashback route, tally, parcel visibility
and actual inventory award; a matching verdict alone is insufficient. Preserve
the deliberate fair-choice differences and incidental canyon history rather than
calling the pair equivalent. Separate branches from the earlier native saves
supply the remaining fair producers and capacity boundaries. This larger arc is
an evidence milestone, not permission to add progression writes before the
ownership and converted-continuation gates above pass.

Confirmed resource reads do not change checkpoint fingerprints or write masks.
Post-Marle counter `21` remains a research boundary: the existing later saves
have converted ancestry, and native return travel is a separate requirement.

The first reload runner checks captured bytes offline. It does not drive
gameplay, prove a process was fresh, or authenticate capture origin. Process
records and gameplay observations remain separate evidence. A future route
runner should grow from repeated stable routes; arbitrary frame delays are not
a portable gameplay test.

CT-025 is complete: the repository-wide Xenon absolute C, module B and average A
gate passes and runs in CI. The refactor preserves conversion decisions, reports
and byte ownership; native gameplay acceptance remains a separate gate.

## Gate for every new progression family

Each experiment has one explicit starting state and one stopping state. It is
complete only when all of the following are recorded:

- Source/template versions, hashes, slots and ancestry; independent native
  controls where needed to distinguish conversion artifacts from game behavior.
- All changed event, key, party and location state classified; unknown bytes
  remain bound or the conversion is rejected.
- A complete coupled plan with only declared writes, valid selected checksum
  and untouched other slots; negative cases reject incompatible histories.
- Immediate normal save and fresh reload before a map transition can repair
  location caches, followed by the relevant story, battle and pickup checks.
- An actual game-written forward return used for the reverse leg, with ordinary
  item use, rewards, and any representability loss accounted for.

After the early return/trial boundary, split each later campaign package into
these same experiments: one recruitment, key acquisition, vehicle change or
branch at a time. Do not copy a whole event buffer to get through a milestone.

## Completion boundaries

A limited release may claim only its independently reproduced scenarios.
Shared-campaign completion additionally needs repeated platform switches from
the opening through an ending, plus contrasting optional histories. NG+,
alternative endings and DS-exclusive systems are separate explicit gates.
Unrepresentable DS state needs an agreed loss/preservation policy; a warning or
sidecar recommendation is not proof that a later return restores it.

The largest uncertainty is whether story dependencies can share a small set of
verified rules or require many scene-specific cases. The map and experiments
should answer that before committing to a completion date.

## Active block: early campaign through prison

September 28, 2026. Continue the independent native histories rather than starting
another isolated fair experiment. Work is split into three concurrent tracks:

1. SNES: the verified 600 AD arrival save through rescue, Marle recovery, return
   to 1000 AD, trial and first prison parcel interaction.
2. DS: recover departure from the verified fair save, establish the missing
   600 AD save/reload, then follow the same arc with its contrasting fair choices.
3. Runtime reliability: reject stale control acknowledgements in the shared
   Python client; evaluate an isolated, command-enabled Cocoa wake-up change
   against an unmodified build before adopting it at a normal-save boundary.

Use ordinary gameplay for purchases, equipment, healing and all story progress.
Freeze normal saves and fresh-process reload evidence at the available major
boundaries. Keep failed attempts, interim dialogue captures and incidental
pickups separate from settled checkpoints. Do not replace or mutate historical
evidence. Raw payloads remain under `local-data/runtime-probe/early-arc-20260928/`.

The current [checkpoint set](../data/early_arc_native_controls.json) includes the
recovered DS 600 AD and Lucca-recruited world save/reloads, plus SNES Headquarters
arrival after completing the church organ. Separate branches
on both platforms verify initial Pendant refusal followed by attempted sale.
Twenty-two cases pass 209 exact regions and fifteen explicitly recorded difference regions:
ten DS character regions, the native SNES Headquarters event and third-location
cache changes, the SNES pre-parcel third tuple, and the DS Hall tertiary tuple and locals. The DS world-save local
buffers match exactly; the Hall save instead records two changed local bytes after
initialization. Their individual meanings remain unresolved.
Both platforms verify absent-cat then returned-cat order, retaining both flags;
their paired full event buffers match. DS also verifies return-first order and
revisiting the girl without an escort; the cat remains beyond the coordinate
threshold, so that observation alone does not prove the existing-flag fast path.
Both platforms now have a normal post-organ world save and fresh reload. Four
additional DS event bytes are bound to the inn return tuple by paired static
producer/consumer evidence and two native DS inn destinations. This positive
trace is not an exhaustive ownership audit. The Gato cap attempts ended after
one victory and normal save/reload each; upper-cap acceptance remains open.
The main campaign runs continue.
The bounded household audit verifies shared arithmetic and map-entry local-buffer clearing, with
explicit qualifications for DS callbacks and resume paths.

The shared Python control client is implemented and tested. The isolated
[frontend qualification](../data/runtime_control_reliability_evidence.json)
rejects self-wake alone and qualifies self-wake plus corrected countdown ordering
with explicit VRR pacing and `--start-paused`. Native DS and SNES fresh reloads
now corroborate this fast-forward-OFF setup. Historical stall prevention,
minimized-window operation and fast-forward-ON behavior remain unverified.

For the first trial controls, select answers that leave event `50=00`, then
observe whether the seven votes match the independently traced predicates.
The [native trial record](../data/native_trial_controls.json) confirms all seven
SNES votes: innocent, innocent, innocent, innocent, innocent, guilty, innocent.
Its parcel increases Ether from one to four; a fresh-reload repeat interaction
grants nothing. Three guilty votes and one Ether remain predictions for DS.
The verdict alone cannot distinguish these histories.

After those observations, compare full event buffers, key inventory, party,
location histories and retained metadata. A new same-stage or progression
transport profile requires an explicit coherent write contract, independent
review, both converted continuations, and normal save/fresh reload. Unknown
differences remain bound or rejected. If the evidence does not support that
contract, record the exact remaining blockers instead of widening fingerprints.

The independent native SNES run has now defeated Yakra, completed Frog's
farewell and recovered Marle, with normal saves and fresh reloads immediately
outside the castle at world `(35,26)` on both sides of recovery. The
[native comparison](../data/native_marle_checkpoint_audit.json) retains exactly
six fingerprint differences: two party entries, three third-location-history
bytes and the story counter. The full event buffer changes only `1C→21` at
its counter byte; keys stay unchanged. The matching native DS pair is now frozen too: it retains those six shared
changes plus three script-local bytes and one music-request-history byte. Its
full event buffer also changes only the counter; keys remain unchanged. SNES
has completed its return, trial and first parcel; DS trial remains in progress.
No checkpoint admission follows.

### Candidate after native acceptance: cat and candy choices

An independent review recommends a separate, opt-in experiment between the two
native post-Marle world `(35,26)` families. It would own only event `54&03`
(both cat-history bits together) and `55&30` (candy complaint and its
testimony-flow bit together). All other fair bits, trial phases, household state,
keys, progression and location histories would remain bound and target-owned.
The existing Cathedral progression planner is not the right contract for this
same-stage experiment.

Before admitting or shipping this capability, freeze the matching DS checkpoint
and observe both native trials and actual parcel inventory deltas. Code and
rejection tests may be prepared while the native control finishes. Recognition must reject accumulated
answers, trial/replay phases, special-route state, collected parcels, active
household updates, changed keys and unfamiliar opaque bytes. Do not clear any
of those fields to make an input eligible. Preserve the existing fingerprint
normalization; recognize exact reviewed references for this capability only.

Then require immediate normal save/fresh reload in both converted directions
before travel, followed by all seven votes and the parcel. The expected contrast
is DS receiving SNES history: one guilty vote and three Ether; SNES receiving DS
history: three guilty votes and one Ether. Verify capacity, collection/repeat
behavior, household effects and key changes rather than accepting the shared
verdict alone. Reports must identify the two event-mask exceptions to target
story preservation. Ordinary inventory transport still does not establish
whole-campaign treasure-history equivalence.

The assumption most likely to fail is that the two native families remain on
the same ordinary trial route after swapping those choices. Converted
continuations must establish that; this proposal grants no write permission.

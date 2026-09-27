# Campaign transport work plan

Started September 27, 2026. Target the inspected US SNES and DS versions first.
The goal is shared-campaign continuation with explicit handling of differences,
not lossless representation of DS-exclusive content on SNES.

## Work in small, reviewable blocks

| Block | Deliverable | Acceptance | Task |
|---|---|---|---|
| Reproducible reload checks | One offline runner for both formats, using frozen saves and runtime captures | Existing rescue reloads reproduce; changed payloads, unexpected differences and stale exceptions fail | CT-019 |
| Campaign evidence map | Separate supported checkpoints, archive hints and proposed research boundaries | Every proposed boundary names evidence, missing proof and its next experiment; no location band is treated as a story stage | CT-020 |
| Retained fair history | Classify fair currency, fair choices and Telepod state before the trial consumes them | Independent producers/consumers in both games, contrasting normal-save controls, and explicit ownership or refusal for each relevant bit | CT-021 |
| First return through time | A coherent post-Marle/return-to-present boundary | Native controls, location/history and party/key coupling, then both converted continuation and immediate reload checks | CT-022 |
| Character behavior matrix | Close one equipment, growth or technique family per experiment | Native and converted outcomes agree, including subsequent normal save/reload; opaque exceptions stay explicit | CT-023 |
| Existing complexity debt | Simplify one reported module at a time without changing its contract | The configured complexity gate passes alongside behavior and preservation checks | CT-025 |
| Independent limited release | Reproduce advertised scenarios on independent saves | Supported versions and exclusions are explicit; complete conversion/gameplay/reload reports are reproducible | CT-024 |

CT-011 and CT-012 remain umbrella fidelity work. Completing these blocks does
not automatically complete either umbrella. The campaign map in
[`data/campaign_progression_map.json`](../data/campaign_progression_map.json)
is the source of truth for later research packages. Its arc labels are proposed
work groupings, not new runtime classifiers or write permissions.

## Current iteration

1. Build the common save-to-runtime comparison runner and migrate recorded
   rescue reload checks into a hashed fixture manifest. Keep explicit byte
   differences distinct from exact equality; do not mask DS cache differences.
2. Publish the campaign map and audit the already recorded post-Marle saves.
   Reuse the unchanged checkpoint fingerprints. Record their ancestry and
   unmatched location/history bytes before considering broader admission.
3. Use that audit to choose the next experiment. A separate profile for another
   nearby save position is worthwhile only if it enables useful continuation;
   avoid accumulating aliases that bypass an unresolved time-travel boundary.

The first two deliverables are complete. The
[reload regression result](../data/runtime_reload_validation.json) reproduces
five cases and 34 regions. The
[post-Marle audit](../data/post_marle_checkpoint_audit.json) confirms the counter
and roster transition but retains 15 unresolved DS metadata differences and
different location histories. The fair/trial gap survives that transition, so
CT-021 is next; this iteration adds no new checkpoint admission.

Software validation passes 1,206 tests with full statement/branch coverage, Ruff
and basedpyright. The repository-wide Xenon gate still fails on 18 pre-existing,
unchanged files; the two new files pass it. CT-025 records that debt separately.

The first runner rechecks captured bytes offline. It does not drive gameplay,
prove a process was fresh, or authenticate a capture's claimed origin. Existing
process records and gameplay observations remain separate evidence. A future
capture/route runner should grow from this contract after repeated routes are
stable; arbitrary frame delays are not a portable gameplay test.

## CT-021: first progression experiment

The existing retained-event audit identifies event `52` as a fair accumulator,
event `55` bits `02/04/20` as durable choices read by the Courtroom, and event
`56` as Telepod interaction history. These are not scratch bytes. Before adding
trial transport:

1. Trace each differing bit's producer and downstream reader in both ROMs;
   distinguish verified mechanics from inferred dialogue meanings.
2. Capture contrasting normal-save histories with controlled choices. Track
   currency spending, Pendant/key state, and all 512 event bytes.
3. Observe which trial outcomes change and which history must travel with the
   source. Do not infer equivalence from an equal chapter counter.
4. Propose the smallest coherent ownership change, get one independent review,
   and only then implement guarded writes and test the full continuation.

Post-Marle counter `21` is the nearest observed stage, but current saves are
converted descendants. Native controls and actual return travel remain separate
requirements. The new audit does not register another profile by itself.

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

# Character boost and growth validation block

**Completed historical protocol.** Use the
[current roadmap](../../docs/overview/roadmap.md) for new work. This bounded CT-023
experiment on the inspected US games started September 29, 2026 at 15:14 UTC.
Its four-hour budget reserved the last hour for evidence review, corrections,
checks and publication.

The planned runtime block and adopted second threshold are complete. Both
native sibling pairs and all four converted routes passed, with 32 normal-save/
fresh-reload pairs and eight existing-source loads counted separately. See the
[results and qualifications](../../docs/implementation/character-boost-validation.md).
The broader character families remain open.

## Target behavior

One ordinarily acquired Power Tab / Strength Capsule applied to Crono must
remain effective after equipment recomputation, later level growth, normal
save/reload and actual cross-platform return trips. Record permanent growth
inputs separately from base strength, effective stats and weapon attack.

Use the existing source-exact inventory profiles. This block grants no new
story, item-pickup, party-membership or opaque-byte write ownership. Cap behavior,
other stat items, accessories and other characters remain separate work.

## Preconditions and native controls

1. Identify independent ordinary native saves on both platforms. Record complete
   ancestry, game/core/runtime hashes, active party, keys, equipment, inventory,
   level, total EXP and remaining EXP. Converted or manually edited saves cannot
   stand in for native controls.
2. Acquire the mapped item normally if needed. Keep its pickup flag and bag
   transition separate from consumption. Preserve a pre-use normal save and
   fresh-process reload on each platform.
3. Independently review both games' item effect and growth/recomputation paths
   before consumption. Declare the expected item count, baseline and stat deltas;
   do not derive expected behavior from the candidate result.
4. Branch boosted and unboosted native controls from the same pre-use save.
   The boosted branch consumes exactly one item. Both branches exercise the
   same ordinary weapon exchange and level threshold, retaining comparable
   level, EXP and loadout checkpoints. Record incidental combat damage separately.

## Converted routes and actual returns

Convert each native post-consumption, pre-growth save into the other platform's
native pre-use template. Require loss-free conversion, exact ordinary bag counts,
valid selected-slot checksum, declared writes only, all 512 template event bytes
preserved, and unchanged input files, other slots and unowned bytes.

For each direct route:

1. Save normally and reload in a fresh process immediately after import.
2. Exchange ordinarily owned weapons and restore the original loadout. Compare
   inventory conservation and baseline/base/effective stat behavior with the
   corresponding source-platform native control. Save and freshly reload.
3. Cross a measured level threshold through ordinary battles. Record rewards,
   level, EXP/countdown, HP/MP and full stat records; save and freshly reload.
4. Compare the same level/loadout against boosted and unboosted native siblings.
   A higher attack number alone does not establish permanent boost retention.

Use each actual game-written direct endpoint as a reverse source, with its
original native pre-use save as the destination template. Recheck immediate
save/reload, consumed-item absence, equipment recomputation and saved boost
retention. A second matched growth threshold, with corresponding native controls,
was adopted at 15:40 UTC as the extension below.

## Evidence and stopping rule

Capture complete character and technique records, ordinary/key inventory,
resources, names, party, events and location history. Preserve battle/menu/save
phase distinctions and actual current versus maximum HP/MP. Exact native stat
comparisons require the same level and loadout; do not claim random damage or
healing equivalence.

Reload cases use independently justified expectations. The eight previously
observed DS character differences are reference-specific evidence, not a blanket
mask. Investigate new differences before accepting a checkpoint.

Use only the qualified isolated runtimes, ordinary input, normal saves and
read-only captures: no cheats, save/RAM edits, savestates or fast forward.
SNES and DS have separate runtime owners and private directories under ignored
`local-data/runtime-probe/character-boost-20260929/`. Preserve prior evidence and
stop only owned emulator and sleep-prevention processes.

Publish the achieved scope, unresolved findings and limitations after independent
review. Run relevant repository checks and publish the curated evidence.
Do not declare the broader behavior families complete or silently
replace failed acceptance with a weaker claim.

## Adopted second threshold — 15:40 UTC

Both pre-use controls remain at level 2 after ordinary acquisition. Preserve
boosted and unboosted native checkpoints at levels 3 and 4 on each platform.
Each direct converted route grows from 2 to 3; its actual game-written return
grows from 3 to 4 after immediate reload and equipment recomputation. Compare
each played boundary to its originating native boosted control and the matched
unboosted sibling. Keep the measured transition and reward ledger separate from
stat-projection equality.

The [static contract](../../data/character_boost_static_evidence.json) records the
item-effect and growth expectations reviewed before consumption. Immutable
method reviews separately record each checker's scope. Baseline 5 versus 6 predicts
strength 6/7 at level 2, 7/8 at level 3 and 9/10 at level 4. Normal sword02 attack
is respectively 11/13, 13/14 and 15/17. Battle-teardown effective stats may be
stale; record them, then compare the separately captured menu/save phase.

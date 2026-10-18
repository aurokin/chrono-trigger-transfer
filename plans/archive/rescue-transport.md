# Rescue progression and round-trip invariants

**Completed historical protocol — September 26, 2026.** The
[result report](../../docs/implementation/rescue-progression-evidence.md) defines
the accepted checkpoint and exclusions. Dated pending steps and test counts
below preserve the investigation's state at that time. Use the
[current roadmap](../../docs/overview/roadmap.md) for new work.

Started September 25, 2026, after the repeated ordinary-inventory milestone.
This block implements a second bounded story-transition family with explicit
event, roster, and return-location ownership in both directions. Earlier dated
sections preserve the investigation history; current acceptance is recorded in
[data/rescue_transport_validation.json](../../data/rescue_transport_validation.json).

## Work sequence

1. Independently trace the Cathedral rescue and castle scenes in both US ROMs.
   Identify persistent flags, chapter thresholds, party operations, rewards,
   and exit/return-location consumers. Keep unconfirmed state unowned.
2. Play the next sequence from the previous normal saves. Capture distinct
   stages around rescue, castle return, and party changes; save normally and
   establish reproducible native references on both platforms.
3. Compare the native state and get a second opinion on the proposed ownership
   boundary. Implement only a coherent, independently supported checkpoint;
   fail closed when coupled player or story state cannot transfer.
4. Convert through the new checkpoint in both directions using earlier target
   templates. Observe gameplay continuation, normal saving, and fresh-process
   reloads. Keep incomplete runtime steps explicit.
5. Close the remaining CT-014 name/resource/timer and disabled-group invariants.
   Fix concrete defects exposed by those tests without changing unrelated policy.
6. Consolidate evidence, current contracts, and task status; run required checks,
   stop isolated runtimes, and commit/push the completed work.

## Initial evidence

- Independent SNES and DS traces identify Command map `0xC6` as the rescue
  scene, with story counter `0x1B` followed by a return to castle map `0x78`.
- The castle scene advances again and removes Frog. These are coupled stages,
  not interchangeable saves with the same boss result.
- The name audit found a valid SNES ellipsis sequence that expands beyond the
  DS field size. The planner now reports that representability failure before
  writing, preserving the individual target name and blocking coupled checkpoints.

No new story writes or gameplay claims follow from this plan alone.

## September 25 checkpoint

Steps 1 and 5 are complete. Both ROMs corroborate the rescue stages; the
partial transport invariants now cover names, resources, timers and disabled
groups. Concrete fixes handle DS name capacity, inactive party identity, explicit
checkpoint stage recognition, and mandatory gold/save-count transfer. All 1,110
tests pass with full statement/branch coverage; lint and type checks pass.

Step 2 now includes normal SNES saves after the Headquarters puzzle, before
Yakra, and on the overworld after the rescue and Frog's farewell. The post-rescue
save reloads in a fresh process with identical events, location and roster.
Counter `1C` alone is insufficient: farewell completion also sets `A1&20`, and
the game retains two inactive Frog markers in its full roster. The direct Hall
save-point menu path sets an encounter-suppression latch, cleared on returning
to Headquarters. The independent DS main-menu pre-Yakra save retains00 instead
of the SNES reference08, so the rescue candidate copies the actual source bit.

Hashes, converted-save ancestry and limits are recorded in
`data/rescue_runtime_progress.json`. An independent DS run from the original
pre-recruitment save is underway. DS post-rescue captures, new profile ownership,
and bidirectional rescue transport validation remain pending. Native gameplay
and static traces do not establish conversion acceptance.

## Rescue boundary review

The next opt-in profile must recognize only the recorded post-farewell `1C`
family. Earlier throne-room `1C` and later Marle-recovered `21` are distinct
stages. Keep current fingerprint masks and coupled player-state requirements;
enumerate accepted stages explicitly. Independent DS conveyor-flag evidence now
corroborates the east-stair reload and movement consumers. The native DS save
and cross-platform comparison remain prerequisites.

The runtime round trip must first save and fresh-reload each converted overworld
output **before entering another map**, preserving that game-written file for
the reverse leg. Castle entry otherwise replaces location history and could hide
a bad starting state. From separate copies, test castle entry/exit and one Marle
recovery followed by battle/save/reload, and revisit Sanctuary, Headquarters,
Royal Guard Hall and Command to exercise puzzle geometry, the Hall latch reset,
and absence of repeated rescue/rewards. The reverse source must descend from
the converted DS output; an independent native DS source is additional evidence.

Preserving secondary location history is the most uncertain assumption. Verify
unowned chest/key equivalence across the exact references as well; recognizing
each file independently does not prove that their unowned progression agrees.
The traced SNES battle tail can remain preserved for the examined consumers;
future Frog rejoin and the DS counterpart remain outside that evidence.

## Treasure mismatch found September 26

The exact original templates have equal unopened Cathedral chests and matching
Pendant ownership, but differ on two castle pickups: Queen's Chamber Ether at
event `04&40` and Queen's Tower Potion/Tonic at `1E&08`. Independent SNES and DS
record tables and pickup consumers identify the same rewards and bits. These
are the only differences in the full 64-byte chest bitmap across all seven
existing references; all SNES references retain both opened, all DS references
retain both closed. Keeping those flags from the target can duplicate pickups
forward and remove available treasure in reverse.

The first correction copied those two source flags alongside the bag. No
fingerprint mask is relaxed. This correction also applies to the earlier
Cathedral profiles; their historical runtime results remain historical, and
new game-written return families must be observed before admission. The rescue
policy initially had only synthetic boundary tests. Separate registered profiles
and observed references now exist; see the September 26 completion below.

The corrected Cathedral output now passes immediate DS save/fresh reload and
both castle chest interactions: each reports empty without awarding anything.
That frozen game-written DS save converts back to the original SNES template;
immediate save/fresh reload and a forest battle/save/fresh reload pass. The
corrected return is an explicit eighth fixture in
`data/repeatable_transport_cases.json`, which reproduces the runtime-tested
output exactly. These checks close the treasure correction, not rescue transport.

A subsequent audit of event bits outside the chest bitmap identified a third
pickup mismatch: `event1D3&08` controls the Guardia Forest (Middle Ages)
Power Tab/Strength Capsule sparkle. Both games hide it when the bit is set and
set the bit before awarding the item. That flag must travel with inventory and
character stats to avoid repeating a permanent-stat reward. The planner now
copies it without relaxing fingerprints. The corrected output passed immediate DS save/fresh reload and tested no-award
forest interactions, followed by a game-written reverse SNES battle/save/fresh
reload. Its new exact return fingerprint replaces the earlier two-chest-only
descendant; that old hash is rejected and its evidence retained historically.

The provenance audit also retired the older DS pre-organ and post-organ
references: both descended from conversions that lost pickup flags. An
independent native DS post-organ church save replaces the latter. Its current
production SNES conversion passed immediate save/fresh reload, a positive
Power Tab pickup, repeated interaction without a second award, and another
normal save/fresh reload retaining the item and collection flag. This tests
uncollected availability as well as the earlier collected-state checks.
A subsequent separate native-DS-derived SNES branch also collected both castle
chests once, checked repeat interactions, and passed normal save/fresh reload
with both collection flags and awards retained.
See `data/checkpoint_reference_provenance.json` and
`data/retained_event_evidence.json` for ancestry and runtime limits.

## September 26 native comparison and implementation

The independent DS run now reached the post-farewell world checkpoint and
fresh-reloaded its normal save. Full event comparison and serialized roster
match the proposed boundary; only known baseline history, three pickups and
the route-specific Hall latch differ across platforms. Separate rescue profiles
now admit these exact references without changing masks. Eleven offline fixture
cases pass; converted immediate save/reload and the two continuation branches
in each direction are complete. See
`data/rescue_checkpoint_comparison.json` for the comparison and second opinion.

## September 26 completion

CT-018 is complete for the recorded post-farewell `1C` family. Both production
outputs saved and fresh-reloaded before movement. Separate copies passed castle
reentry, one Marle recovery, an ordinary battle and save/reload; other copies
traversed the Cathedral's open passage, completed conveyor and empty rescue
altar, then saved and fresh-reloaded. The reverse source is the actual converted
DS normal return. All isolated runtime processes were stopped.

The final implementation passes 1,154 tests with full statement/branch coverage,
lint, type checks and eleven offline conversion cases. Independent boundary and
final code reviews found no additional ownership defect. Diffwarden was
unavailable because its configured model was unsupported by the local account.
Hashes, item use, battle rewards, reload comparisons and limits are recorded in
[data/rescue_transport_validation.json](../../data/rescue_transport_validation.json).

Subsequent work established bounded
[cat/candy-history](../../docs/implementation/cat-candy-transport-validation.md) and
[Silver Points](../../docs/implementation/silver-points-transport-validation.md)
profiles, plus selected early-party and strength behavior. Those are separate
contracts and do not widen this rescue family. General location transport and
an entire converter-only playthrough remain unverified.

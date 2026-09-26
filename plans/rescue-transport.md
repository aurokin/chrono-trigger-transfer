# Rescue progression and round-trip invariants

Started September 25, 2026, after the repeated ordinary-inventory milestone.
The next acceptance target is a second bounded story-transition family with
explicit event, roster, and return-location ownership in both directions.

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
  DS field size. The current forward planner incorrectly calls it exact before
  the writer rejects it; the fix must expose representability in the plan.

No new story writes or gameplay claims follow from this plan alone.

## September 25 checkpoint

Steps 1 and 5 are complete. Both ROMs corroborate the rescue stages; the
partial transport invariants now cover names, resources, timers and disabled
groups. Concrete fixes handle DS name capacity, inactive party identity, explicit
checkpoint stage recognition, and mandatory gold/save-count transfer. All 1,110
tests pass with full statement/branch coverage; lint and type checks pass.

Step 2 reached a normal SNES Headquarters save and a fresh-process reload.
The raw save is preserved locally; hashes and limits are recorded in
`data/rescue_runtime_progress.json`. Both-platform post-rescue captures, new
profile ownership, and bidirectional rescue runtime validation remain pending.
Continue CT-018 from that save; do not treat the static traces as promotion.

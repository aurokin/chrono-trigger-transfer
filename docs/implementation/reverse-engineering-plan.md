# Controlled Research Methods

Use the [milestones](../../plans/project-completion.md) for work order and status,
the [process](../../plans/process.md) for evidence tiers, and the
[implementation plan](implementation-plan.md) for architecture. This document
preserves reusable experiment methods; it is not a second roadmap. Static ROM
analysis, save comparison and gameplay are all available; pick the one that answers
the question most directly.

## Evidence discipline

Start with a named question and an expected observable change. Use existing
archive evidence where it tests that hypothesis, but do not require another
archive sweep before collecting a controlled fixture. Public edited saves
cannot establish a field's meaning through correlation alone.

Record the game region/version, emulator/core, file and slot, hashes, visible
values, and exact action. Keep raw saves, ROMs, screenshots, tools, and logs under
ignored `local-data/`. Commit derived conclusions and provenance. Retain failed
hypotheses with their assumptions so they are not repeated.

A game action may change several fields at once. Record those changes and use
control pairs to distinguish timer, save-count, battle rewards, and story
churn. Do not describe a contaminated pair as a single-variable experiment.

## Character and battle state

MP location is solved: DS max/current MP are `+0x0C/+0x0E`; level is `u8 +0x19`.
The [runtime corrections](runtime-mapping-corrections.md) supersede the old
archive status interpretation. A save-comparison method for character behavior:

1. Record visible total EXP, next-level distance, level, HP/MP, learned techs,
   and attack/defense/magic defense before a battle.
2. Gain EXP without leveling when possible, save in-game, and compare.
3. Capture a separate level-up pair to distinguish total EXP, next-level
   distance, growth, and learned-tech/tech-point changes.
4. Equip and unequip one item with known effects while other state is stable;
   compare base stats, current stats, and combat caches separately.
5. Take damage or spend MP, save, reload, and check current versus maximum
   fields. `+0x10` is now identified as base max HP; test accessory-adjusted
   effective maximum separately.

The old EXP analysis grouped by MP instead of level. If those comparisons are
needed again, use corrected level `+0x19`. [Character validation](character-fidelity-validation.md)
has since established EXP/next-level semantics and combat fields. The earlier
in-game save did not repair mismatches automatically, so transferred fields
need explicit mapping. M9 later closed the character families on ROM parity and the
corpus state check ([record](character-parity-validation.md)).

## Map, era, and story

Use the detailed [map/story fixture design](progress-map-vs-story-controlled-fixture.md).

1. Capture adjacent-map saves without intentionally advancing an event.
2. Capture one story trigger while holding map and party as steady as possible.
3. Compare both changed-range sets; repeat the transition before promoting a
   story bit or state value.
4. Compare corresponding SNES and DS transitions, including party availability,
   key items, era, position, and spawn validity.

DS `0x204A` is a save-mode byte (5 world, 3 field, 2 End of Time in native saves),
not an era; the campaign planner writes it with the location. DS `0x0D41` upper seven
bits are the joined-character mask. Late `0x2056..0x20D2` region hypotheses remain
leads, not a write contract. A matching progression band does not prove event-state
compatibility.

## Names and adjacent metadata

For `names-padding`, rename one character with short, exact-length, and
shorter-than-before payloads; compare the full 16-byte DS stride. Establish
termination and tail semantics independently from the visible 10-byte payload.

For `party-region-metadata`, repeat a party-only change in the same slot with
minimal timer drift. Classify nearby changes as timer, known metadata, or still
unknown. Keep `0x0D5C`, `0x0D70`, and unexplained tail bytes preserved.

## Promotion gate

Before granting new write ownership:

1. Identify the candidate offset/encoding and independent semantic evidence.
2. Reproduce the intended behavior with a controlled fixture or verified ROM
   code path, and test game interpretation where it affects play.
3. Add a focused regression with independent expected values and preservation
   checks; do not construct the expected bytes from the constants under test.
4. Update the machine-readable mapping, current format reference, and evidence
   record, including remaining limits.

Read-side decoding can precede write ownership. Reverse conversion additionally
needs representability and loss rules; see [reverse representability](reverse-representability.md).

## Existing evidence to consult

- [Runtime corrections and experiment](runtime-mapping-corrections.md)
- [Archive corpus and local evidence index](archive-corpus-summary.md)
- [Field-family scoreboard](reverse-engineering-scoreboard.md)
- [Progress validation](progress-validation.md)
- [Research streams](../research/README.md)

The original status, MP, and EXP archive notes remain historical observations,
clearly marked where their interpretations were disproved.

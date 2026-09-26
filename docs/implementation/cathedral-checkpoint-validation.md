# Cathedral Checkpoint Validation

On September 25, 2026, a bounded DS → SNES recruitment experiment used the
**original pre-Frog SNES template**, transferred a small explicit checkpoint
patch, and continued through the organ passage, a battle, a normal save, and a
fresh-process reload. This removes the independently advanced return-template
requirement for this experimental fixture. Production story transport remains
disabled.

The reproducible map is [cathedral_checkpoint_validation.json](../../data/cathedral_checkpoint_validation.json).
Raw saves, screenshots, logs, and read-only RAM captures remain ignored under
`local-data/runtime-probe/story-transport-20260925/`.

## Inputs and preparation

The source is slot 1 of the previously game-written DS
`checkpoint-after-event.sav`: Frog recruited, organ unopened. The target is
slot 2 of `story-snes-before.srm`, the original pre-recruitment SNES save.
The [earlier experiment](converted-gameplay-validation.md) records their history.
The source DS trajectory still descends from a manually positioned fixture.

First, ordinary `ds-to-snes` conversion with `chrono_trigger.snes.default`
produced `reverse-default.srm`. It transferred supported names, character/tech
state, ordinary inventory, resources, and time. As designed, it preserved the
template's party membership and progression.

A separate local experiment then applied explicit `PatchWrite` entries through
`SnesSlotWriter`, with these assertions:

- Source counter `0x15`, target counter `0x12`.
- Source roster `00 02 04 01 80 80 80 80 80`, target roster
  `00 02 80 01 80 80 80 80 80`.
- Both current map words exactly `0x1F1`, the observed 600 AD overworld.
- Transfer the source's full nine-entry roster and upper seven joined bits;
  preserve the target joined byte's unowned low bit.
- Transfer the source's same-map X/Y; preserve secondary location tuples,
  facing, unknown event flags, and battle-result scratch.

The prepared result, `reverse-checkpoint-probe.srm`, differs from ordinary
conversion at only four payload bytes plus the selected slot checksum:

| SNES slot offset | Before → after | Meaning |
|---|---|---|
| `0x582` | `80 → 04` | Frog fills the third active slot |
| `0x5AF` | `E0 → E8` | Frog joined bit |
| `0x5F6` | `22 → 23` | Saved Y, 34 → 35; X remains 25 |
| `0x603` | `12 → 15` | Recruitment chapter counter |

The other roster entries and X already matched. The local plan still explicitly
lists them. A byte-diff assertion confines the patch to its declared offsets and
the selected checksum; no other slot changes. Event offset `0x1EE` remains the
template's `0x51`, and organ bit `0x0FF & 0x10` starts clear.

## Observed gameplay

The isolated Snes9x 1.63 runtime loaded the cartridge save normally, without a
savestate. The menu showed Crono, Lucca, and Frog, with source-derived stats:
Crono EXP 497 / next 123; Lucca HP 89/101; Frog HP 128/128.

Re-entering the Cathedral skipped the completed Nagaette/recruitment sequence.
The party interacted with the organ; the passage opened and read-only RAM
confirmed event offset `0x0FF` became `0x10`. The party entered the next room
and won the stairs Gnasher battle.

Lucca advanced from level 4 to 5: EXP 224 → 240, next EXP 16 → 160,
maximum HP 101 → 114, and maximum MP 18 → 20. The status menu and independent
post-battle character RAM capture agree. Crono EXP advanced 497 → 513.

The party exited to the world map and saved normally into slot 2.
`SAVE_FILES` then flushed SRAM, producing `reverse-game-saved.srm`. Independent
parsing confirms counter `0x15`, joined mask `0xE8`, three-member roster,
organ flag `0x10`, and Lucca's level 5 / EXP 240.

The owned emulator process was terminated and a new process launched with that
game-written SRAM. Normal Start/A/A loaded slot 2. The status menu again showed
Lucca level 5, HP 89/114, MP 17/20, EXP 240, and next EXP 160, with Frog still
in the party. Re-entering the Cathedral restored the open passage; read-only
RAM still reported organ flag `0x10`. No savestate was used.

## What this establishes

For these exact US saves, the experimentally transferred counter, coherent
roster/joined state, and same-map position suffice to continue the post-recruitment
SNES checkpoint, battle, save, and reload. Keeping battle scratch from the
pre-event template did not prevent the tested continuation.

The [event trace](../../data/cathedral_checkpoint_evidence.json) independently
identifies SNES battle scratch and the persistent organ flag. The
[location trace](../../data/location_static_evidence.json) establishes byte
widths and distinct secondary location tuples.

## Limits and next step

This is a local fixture experiment, not a shipped conversion mode. The normal
CLI still preserves story/location and rejects changed party membership through
its preservation policy. The test does not establish arbitrary chapter mapping,
general map equivalence, vehicle/return-location transport, or a converter-only
round trip. The DS source retains its earlier manual-position provenance.

The assumption most likely to fail outside this fixture is that the same chapter
counter and roster imply the same local event state. They do not: the organ
already demonstrates a persistent flag independent of the counter.

Next, trace DS recruitment/organ consumers and validate the forward direction
against a pre-event template. Define explicit checkpoint guards and reject
unsupported character/tech state before granting a production planner ownership
of the coupled fields. Preserve all other event bits and platform-specific state.

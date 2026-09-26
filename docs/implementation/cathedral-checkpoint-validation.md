# Cathedral Checkpoint Validation

The opt-in `chrono_trigger.ds.cathedral_experimental` and
`chrono_trigger.snes.cathedral_experimental` profiles now pass a bounded
SNES → DS → SNES gameplay round trip using the **original pre-Frog templates**.
The tested trajectory needs no manual save patch or savestate. Default profiles
still preserve story, location, and party availability.

The current reproducible map is
[cathedral_profile_validation.json](../../data/cathedral_profile_validation.json):
42 hashed local artifacts, input/output slots, ROM/core versions, save-state
summaries, event deltas, screenshots, and the negative CLI result. Payloads remain
ignored under `local-data/runtime-probe/story-transport-20260925/`.

## Shipped boundary

The [checkpoint model](../../data/cathedral_checkpoint_model.json) defines three
native reference families per platform: pre-Frog, post-Frog before the organ,
and post-organ. A source must match one of the two post-event families, and the
target must match its platform's pre-event family. SHA-256 fingerprints cover the
whole selected slot after masking only documented variable player fields, the
DS checksum, and battle-result scratch. Inventory, unknown character bytes,
unowned tech bits, secondary locations, and all other event/opaque state remain
bound to the references. Equal chapter counters alone are insufficient.

The profile requires complete names, all confirmed character/equipment fields,
and coupled tech writes, without loss or preservation of those fields. Failure
adds an error that prevents any output save. Successful plans own only:

- Recruitment counter `0x15`.
- Organ state `0x00` or `0x10`, selected from the recognized source family.
- Nine-entry roster `00 02 04 01 80 80 80 80 80` and joined mask `0xE8`.
- X/Y `(25,35)` on the already-matching map `0x1F1`.

Other event bits, facing, secondary locations, battle scratch, and opaque bytes
remain target-owned. Selected-slot checksums are recomputed normally. The
[DS scene/interpreter trace](../../data/ds_cathedral_scene_evidence.json) confirms
recruitment, joined state, and persistent organ handling independently of the
[SNES event trace](../../data/cathedral_checkpoint_evidence.json).

See the [operator guide](operator-guide.md#opt-in-cathedral-checkpoint-profiles)
for explicit-template dry-run examples.

## Profile round trip observed September 25, 2026

The native source is `story-snes-after.srm`, slot 2, after Frog recruitment with
the organ still unopened. Forward conversion targets slot 1 of `before.sav`,
the original pre-Frog DS template. The final profile output is byte-identical
to the separately prepared probe used in the DS runtime; equality was rechecked
after implementation. No further save edits were needed.

The DS game loaded Crono, Lucca, and Frog and skipped the completed recruitment
sequence. Playing the organ opened the passage. Both a read-only event RAM
capture and an organ-only normal save differ from the input event buffer at
exactly `0x0FF: 00 → 10`. The party entered the next room and won the stairs
Gnasher battle. Crono EXP advanced 472 → 488, Lucca 199 → 215, and Frog 240 → 256.
A normal world-map save and fresh-process reload retained the party and stats.
Cathedral reentry was also observed; the open passage itself was not fully
framed in that reload screenshot.

That unmodified, game-written DS save became the reverse source. The target was
slot 2 of `story-snes-before.srm`, the **original pre-Frog SNES template**.
The returned save loaded all three party members with the DS-earned state:
Crono EXP 488, HP 62/135, MP 18/18; Lucca HP 64/101; Frog HP 128/128.
Reentry skipped recruitment, and the party entered the already-open passage
without interacting with the organ. A second stairs battle advanced Crono EXP
to 504, Lucca to 231, and Frog to 272; Crono HP became 44/135.

The party saved normally into SNES slot 2. Independent parsing confirms valid
checksums, counter `0x15`, organ `0x10`, the coherent roster/joined mask, and the
new stats. The owned emulator was stopped and a fresh process loaded the normal
save. The status menu again showed Crono EXP 504 / next 116, HP 44/135, MP 18/18,
and all three party members. Both isolated runtimes were stopped afterward.

A real CLI negative check changed an unrelated source event byte and recomputed
the checksum. Conversion failed with an error-level plan and created no output.
Focused tests also cover mismatched templates, inventory, map, roster, opaque
state, missing metadata, invalid checksums, and incomplete coupled transfers.

## Remaining limits

This closes CT-016's bounded gameplay acceptance. It does not establish a full
or indefinitely repeatable playthrough. The final SNES battle awarded a Revive;
the resulting inventory change means that save no longer matches a recorded
source fingerprint. The guard was not weakened to admit it.

General story mapping, source-faithful inventory/key-item policy, vehicle and
return-location state, other regions, and arbitrary party changes remain open.
The post-organ SNES → DS variant has unit/static evidence but was not separately
exercised in an emulator. Broaden recognition only with independent fixtures and
consumer evidence; do not turn unknown event bytes into wildcards.

## Earlier reverse recruitment experiment

On September 25, 2026, a bounded DS → SNES recruitment experiment used the
**original pre-Frog SNES template**, transferred a small explicit checkpoint
patch, and continued through the organ passage, a battle, a normal save, and a
fresh-process reload. This removes the independently advanced return-template
requirement for this experimental fixture. At that stage, no shipped profile owned these story writes.

The reproducible map is [cathedral_checkpoint_validation.json](../../data/cathedral_checkpoint_validation.json).
Raw saves, screenshots, logs, and read-only RAM captures remain ignored under
`local-data/runtime-probe/story-transport-20260925/`.

### Inputs and preparation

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

### Observed gameplay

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

### What this established

For these exact US saves, the experimentally transferred counter, coherent
roster/joined state, and same-map position suffice to continue the post-recruitment
SNES checkpoint, battle, save, and reload. Keeping battle scratch from the
pre-event template did not prevent the tested continuation.

The [event trace](../../data/cathedral_checkpoint_evidence.json) independently
identifies SNES battle scratch and the persistent organ flag. The
[location trace](../../data/location_static_evidence.json) establishes byte
widths and distinct secondary location tuples.

### Historical limits

This initial fixture experiment did not establish a shipped mode or a
converter-only round trip. Its DS source retained the earlier manual-position
provenance. The new profile trajectory above supersedes those two limitations
for its own inputs; it does not change the provenance of this older experiment.

The assumption most likely to fail outside these fixtures remains that the same
chapter counter and roster imply the same local event state. The organ is a
persistent flag independent of the counter. The shipped guards therefore bind
all unrelated event and opaque state instead of accepting counter/roster alone.

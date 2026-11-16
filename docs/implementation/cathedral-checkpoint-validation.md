> Historical record: `chrono_trigger.ds.cathedral_experimental`, `chrono_trigger.snes.cathedral_experimental` was retired on November 15, 2026; the campaign profiles supersede it.

# Cathedral Checkpoint Validation

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

The September 25, 2026 version of the opt-in
`chrono_trigger.ds.cathedral_experimental` and
`chrono_trigger.snes.cathedral_experimental` profiles passed a bounded
SNES → DS → SNES gameplay round trip using the **original pre-Frog templates**.
That trajectory needed no manual save patch or savestate. The profiles
also require strict ordinary inventory transport under model version 2; its
implementation, regression checks, and bounded follow-up runtime are complete.
Normal item use, purchase, reverse transfer, SNES consumption/save/reload, and
a further DS conversion/save/fresh reload retained the expected ordinary bag.
The `*.default` profiles preserve story, location, and party availability.

The September 26 treasure audit found that those original templates disagree on
two already-collected castle chests. Checkpoint plans now carry these two source
pickup flags with the ordinary bag. Independent ROM consumers and byte-boundary
tests support the correction; the historical gameplay runs below predate it.
The corrected DS output has now saved normally before any map transition and
reloaded in a fresh process with identical events, roster, inventory, keys and
gold. Its exact `post_organ_treasure_return` family is recognized for the reverse
leg. Both castle chests displayed “It's empty!” with no change to inventory, keys,
gold, events or roster across either interaction. Converting that immediate
game-written DS save back into the original SNES template passed an immediate
save/fresh reload, one forest battle, and another save/fresh reload. The battle
awarded 74G, 10 EXP and 3 TP per active character; Lucca leveled from 4 to 5.
Normal SNES menu sorting preserved item/count pairs. These checks cover the
corrected Cathedral checkpoint. The separate [rescue profiles](rescue-progression-evidence.md)
subsequently completed their own bounded acceptance.
See [treasure evidence](../../data/rescue_treasure_evidence.json).

A follow-up [retained-event audit](../../data/retained_event_evidence.json) found
that `event1D3&08` also differed: it controls the Guardia Forest Power Tab/Strength
Capsule pickup. The planner now copies that source flag with inventory and stats.
The three-pickup output passed immediate DS save/fresh reload; no sparkle was
visible at the pickup tile and tested interactions awarded nothing. This new
normal save replaces the earlier two-chest-only return fingerprint, which is now
rejected. The new game-written return passed SNES normal immediate save/fresh
reload, a forest battle and another save/fresh reload. One same-map tile movement
preceded the first SNES save; no map transition occurred, so location history had
not been replaced by map entry. All six captured regions matched after reload.
Fair currency, trial choices and other unowned event history still come from the
template; the bounded checkpoint does not establish faithful whole-game history.

The reproducible map for that historical trajectory is
[cathedral_profile_validation.json](../../data/cathedral_profile_validation.json):
42 hashed local artifacts, input/output slots, ROM/core versions, save-state
summaries, event deltas, screenshots, and the negative CLI result. Payloads remain
ignored under `local-data/runtime-probe/story-transport-20260925/`.

## Shipped boundary

The version-2 [checkpoint model](../../data/cathedral_checkpoint_model.json)
defines exact references with explicit ancestry. SNES admits the recorded
post-Frog, post-organ and `post_organ_return` sources; its post-organ references
are converted descendants. DS admits the independently played native post-organ
church save and corrected `post_organ_treasure_return`. The older DS `post` and
`post_organ` references were pickup-inconsistent converted descendants, not
native controls, and are now rejected. Their historical observations below remain
retained; see [reference provenance](../../data/checkpoint_reference_provenance.json).
A source must match
an allowed post-event family; the target must match its platform's pre-event
family. Equal chapter counters alone are insufficient.

SHA-256 fingerprints cover the selected slot after documented player-field,
DS-checksum, battle-result-scratch, and validated ordinary-inventory
normalization. SNES uses an ordered key ID/count projection for hashing only:
native sorting may move a key across ordinary entries without changing the
checkpoint identity. Output writes still preserve each target key's physical
ID/count bytes. The full DS key array and every inventory fourth byte remain
bound. Unknown character bytes, unowned tech bits, secondary locations, and
other event/opaque state also remain bound.

Independent ROM consumers identify SNES slot `0x5AD` as saved menu/battle RNG;
model version 2 excludes it from recognition while preserving the output byte
from the template. The additional SNES return reference records its observed
secondary X byte rather than masking secondary locations. See
[inventory evidence](../../data/inventory_transport_evidence.json) for the
six-reference raw audit, final-save differences, and executable proofs.

The profile requires complete names, all confirmed character/equipment fields,
coupled tech state, gold, save count, and exact shared ordinary bag counts without loss or
preservation of those fields. Source and target raw inventory validation rejects
unknown/dummy/DS-only IDs, duplicates, half-empty entries, counts above 99,
wrong-category DS entries, and nonzero ordinary DS fourth bytes. A genuine
source-key difference remains reported while template keys stay preserved.
Missing required writes or another guard failure produces an error and prevents
any output save. In addition to ordinary supported transport, successful plans
own these checkpoint writes only:

- Recruitment counter `0x15`.
- Organ state `0x00` or `0x10`, selected from the recognized source family.
- Queen's Chamber Ether and Queen's Tower Potion/Tonic pickup bits (`event04&40`
  and `event1E&08`), copied from the source. Other bits in those bytes remain intact.
- Guardia Forest (Middle Ages) Power Tab/Strength Capsule pickup (`event1D3&08`),
  copied with inventory and character stats. See the bounded runtime check above.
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

This section records model-version-1 behavior before the strict inventory
policy and fingerprint normalization described above. The native source is
`story-snes-after.srm`, slot 2, after Frog recruitment with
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
The original focused tests rejected inventory changes as part of the full-slot
guard. Current tests instead permit validated ordinary inventory changes and
reject malformed inventory, changed key state, mismatched templates, map, roster,
opaque state, missing metadata, invalid checksums, and incomplete coupled writes.

## Remaining limits

The September 25 trajectory closes CT-016's bounded gameplay acceptance. It does
not establish a full or indefinitely repeatable playthrough. Under model version
1, the final SNES save failed recognition after the battle awarded a Revive.
The later audit found four inventory differences and two other still-bound
bytes: saved RNG at `0x5AD` and secondary X at `0x5FA`. Inventory alone did not
explain that failure.

Model version 2 addresses those distinctions explicitly: strict ordinary counts
may vary, known RNG is normalized for recognition, and `post_organ_return` binds
the independently observed secondary-location state. The shared crosswalk also
now correctly puts SNES `D0..E7` in the DS key category, including Pendant `D6`
→ `5007`; this does not authorize source key writes.

## Current ordinary inventory follow-up

CT-017 extends the game-written return save through a further ordinary inventory
cycle. The post-organ SNES → DS Cathedral conversion loaded in DS, where normal
Potion use reduced quantity 21 → 20 and a market purchase added Shelter 1.
The purchased save transferred through `source_inventory` into a matched
post-organ SNES template. The SNES game consumed the Shelter, saved normally,
and freshly reloaded with the item absent. Conversion into an older DS template
still containing Shelter 1 also produced zero Shelter. The final DS game loaded
with the depleted bag and restored HP/MP. A normal DS save and fresh-process
world/inventory reload retained the same quantities, including no Shelter. This
completes CT-017 for that recorded ordinary-inventory trajectory.

The [repeatable transport record](repeatable-transport-validation.md) separates
the main chain from a DS-consumption branch, offline checks, and remaining
runtime limits. The shop save correctly failed the narrower Cathedral family
guard; the successful ordinary inventory profile preserves template progression
and return position. This does not widen story/location ownership. See the
[inventory contract](inventory-merge-design.md) for the implemented policy.

General story mapping, key/event transport, vehicle and location state and party
changes are carried by the campaign profiles (the defaults since October 17, 2026),
not by this checkpoint profile. Broaden its recognition only with independent fixtures and consumer evidence; do not turn
unknown event bytes into wildcards.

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

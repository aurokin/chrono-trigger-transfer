# Silver Earring on Crono, native SNES control — October 1, 2026 (draft, phase 1)

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This draft covers phase 1 of the CT-023 HP-accessory block: the native SNES
control. Crono equipped the Silver Earring that the
[native campaign](native-campaign-snes.md) obtained on Denadoro. He was healed,
lost and regained the earring, gained a level while wearing it, and was fully
restored. Every saved value matches the
[static contract](../../data/hp_accessory_static_evidence.json) as re-derived
for this save. One contract prediction about RAM before menu entry failed.

The DS native control, both direct conversions and both actual returns
(phase 2) wait for the DS campaign's earring save. The family stays open. The
[route record](../../data/hp_accessory_runtime_validation.json) lists every
checkpoint, hash, failed attempt and the phase-2 plan. All work used the
[runtime harness](runtime-harness.md) from a shell, on port 55398, without
computer use.

## Declared before play

The contract was frozen before any earring play. Its rule R1 gives an
effective maximum of min(999, base + floor(base/4)). Its example rows are
nominal (Crono at level 11, base 202). In this save Crono is at level 15 with
base 262, so every value was re-derived from R1 and written to a declarations
log before each action:

- silver(262) = 327, which is a clamp of 65;
- level 16 gives base 277 (+15) and silver(277) = 346.

The contract file was not edited. Its status says runtime acceptance is
recorded separately.

## Route

The start save was the campaign's frozen `silver-earring.srm` (count 29,
slot 1), at the 0x95 West Face save point. Battle Mode was Wait: the settings
bytes read `80 A0 01` in every checkpoint. The battles were Bellbird and
Free Lancer encounters in 0x94 and 0x90, run with the campaign's scripted
battle driver. No item was used in battle. Each checkpoint was a save-point
save, followed by `rt freeze` and a fresh `rt reload`.

| Checkpoint | Test | Crono current / base / effective | Accessory |
|---|---|---|---|
| pre (after three battles) | — | 239 / 262 / 262 | Bandana |
| equip | T1 | 239 / 262 / 327 | Silver Earring |
| healed (two Tonics) | T2 | 327 / 262 / 327 | Silver Earring |
| removed | T3 | 262 / 262 / 262 | Bandana |
| reequip | T5 | 262 / 262 / 327 | Silver Earring |
| restored (Shelter) | T6 | 327 / 262 / 327 | Silver Earring |
| levelup (level 16) | T7 | 244 / 277 / 346 | Silver Earring |
| post | T8 | 244 / 277 / 346 | Silver Earring |
| removed-low | T4 | 244 / 277 / 277 | Bandana |
| final (re-equip, Shelter) | R5, step 7 | 346 / 277 / 346 | Silver Earring |

The main menu showed the same current/effective pair at each step. The equip
preview showed the boosted maximum before the change was confirmed.

## Results against the contract

- **T1, equip.** Base was unchanged, effective went to 327, and current stayed
  at 239. The Bandana went to the bag and the earring count fell to 0.
- **T2, Tonics.** The first Tonic took Crono from 239 to 289. The second healed
  only the remaining 38, stopping at 327.
- **T3, removal at full.** Current was clamped from 327 to 262, a clamp of 65.
- **T4, removal below base.** At 244 of base 277, current was unchanged.
- **T5, re-equip.** Effective went back to 327. Current stayed at 262 until a
  heal.
- **T6, Shelter.** Crono was restored to 327. Marle went to 228 and Lucca to
  250, each member's own maximum. After the level-up, a second Shelter
  restored Crono to 346.
- **T7, level-up.** Base grew by 15. The level-up left current at its
  battle-end value of 244. After menu entry, and in the save, effective was 346.
  - Inside the battle the battle-record maximum was 327.
  - After the level-up result it was 277.
  - In the next battle it was 346.
- **T8, no double application.** Two menu cycles and one more battle left base
  at 277 and effective at 346.
- **T9, converted parity.** This test belongs to phase 2.

All ten checkpoints match their declarations (`prediction-check.json` in the
block directory).

**Failed prediction.** The contract predicted that before the next menu entry
the record field `+3F` would still hold the old effective value, 327. It held
`05 04` (1029). The agent's own declaration had expected this, from earlier
battles. Menu entry then wrote 346, and every saved `+3F` was correct.

## Findings

- **Battle writeback.** After every SNES battle, with or without the earring,
  `+3F..+40` and `+3D` hold battle-time bytes until menu entry. RAM checks of
  effective HP must be read after menu entry. Base `+05` was always restored to
  the unboosted value.
- **Current above base.** With the earring on, current HP may exceed base after
  battle. Only removing the earring clamps it.
- **Save-point location.** Four of twelve loads differ only in location bytes
  12–13 (12–14 for the start save):
  - The saved value is the room-entry tuple (60, 2, 1). After loading, the live
    value is the standing position (59, 10, 2).
  - It happens only for saves made after the party re-entered 0x95. The other
    seven saves were made without leaving the room after a load, and their
    reloads are exact.
  - As in the [campaign record](native-campaign-snes.md) and the early-arc
    precedent, each of the four cases declares its own exact triples. They are
    fixture-specific observations, not normalization rules. No masks or ranges
    are used. The behavior remains an open finding.

## Reloads

The [reload manifest](../../data/hp_accessory_reload_cases.json) has 10
normal-save reloads and 2 initial loads. The
[report](../../data/hp_accessory_reload_validation.json) passes, and 116 of 120
regions are exact. The other four are the location regions above, and each
matches its case's declared triples.

## Phase-2 preparation

An all-slot SNES writer template was built from the native equip save. An
isolated session made ordinary saves to slots 2, 3 and 1 without moving. The
slots hold counts 32, 33 and 34, and all three checksums are valid. The record
holds the plan for when the DS earring save exists:

- the DS native control;
- SNES→DS and DS→SNES conversions of the T1 and T6 saves, each followed by a
  Shelter, a save and a reload;
- both actual game-written returns;
- the eight DS character triples, copied from the KO-growth manifest.

## Failed attempts

- The first equip save used a token list missing one A. The overwrite dialog
  was cancelled, `Save #` stayed 30, and the save was redone.
- The first A on the item list never opened the party panel. A second A did.

## Limits

- One wearer, one Silver Earring, bases 262 and 277. The Gold Earring and
  near-cap bases are not covered.
- Shelter and Tonics only. No inn (F8/F9), Mid Tonic or Elixir was used.
- SNES only. DS and converted behavior are phase 2.
- Raw saves, captures, screenshots and helpers remain ignored under
  `local-data/runtime-probe/hp-accessory-20261001/`.

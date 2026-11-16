> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Silver Earring on Crono, native and converted — October 1, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block passed for one Silver Earring wearer, Crono. On the
native controls of both platforms he equipped the earring that the native
campaigns obtained on Denadoro ([SNES](native-campaign-snes.md)). He was then:

- healed;
- stripped of the earring at full HP and below base;
- re-equipped;
- fully restored;
- raised one level while wearing it.

The earring saves at T1 (equip) and T6 (restored) were converted in both
directions. Both actual game-written returns were also played.

Every saved value matches the
[static contract](../../data/hp_accessory_static_evidence.json) as re-derived
for each save. Two predictions failed:

- the contract's SNES RAM prediction before menu entry;
- one of the agent's bag counts.

No converter code or write ownership changed. The
[route record](../../data/hp_accessory_runtime_validation.json) lists every
checkpoint, hash, declaration, failed attempt and comparison. All runtime work
used the [runtime harness](runtime-harness.md) from a shell, without computer
use. SNES ran on port 55398 and DS on 55399.

## Declared before play

The contract's rule R1 gives an effective maximum of
min(999, base + floor(base/4)). Its example rows are nominal. Every value
for the actual saves was re-derived from R1 and written to a declarations log
before each action:

| Platform | Start | silver(base) | After one level |
|---|---|---|---|
| SNES | Crono L15, 239 / 262 after three battles | 327 (clamp 65) | L16: base 277, silver 346 |
| DS | Crono L14, 116 / 247 | 308 (clamp 61) | L15: base 262, silver 327 |

The contract file was not edited. Its status says runtime acceptance is
recorded separately.

Five amendments to the recorded phase-2 plan were declared before DS play:

- The DS start is a world-map save, so DS checkpoints are world-map saves.
- DS T2 used one Mid Tonic, because the bag held only two Tonics.
- DS-located restores used the Dorino Inn, because no DS save point was near.
  SNES-located restores used the Shelter at the 0x95 save point.
- DS battle heals used techs only. The DS battle Item menu is blank in these
  saves.
- Gold and bag counts that depend on the route were declared step by step.

## Native controls

Battle Mode was Wait on both platforms: the SNES settings bytes read
`80 A0 01`, and the DS campaign recorded its Config. Battles ran from the
campaigns' scripted drivers.

| Test | SNES Crono (current / base / effective) | DS Crono (current / base / effective) |
|---|---|---|
| T1 equip | 239 / 262 / 327 | 116 / 247 / 308 |
| T2 heal to full | 327, the second Tonic healed 38 | 308, the Mid Tonic healed 192 of 200 |
| T3 remove at full | 262 / 262 / 262 | 247 / 247 / 247 |
| T5 re-equip | 262 / 262 / 327 | 247 / 247 / 308 |
| T6 full restore | 327 (Shelter) | 308 (Dorino Inn, 50 G) |
| T7 level-up | 244 / 277 / 346 | 203 / 262 / 327 |
| T8 no double application | 244 / 277 / 346 | 197 / 262 / 327 |
| T4 remove below base | 244 / 277 / 277 | 197 / 262 / 262 |
| Re-equip, then restore | 346 / 277 / 346 | 327 / 262 / 327 |

In the T6 restores the other members filled to their own maxima. The menus
showed the same current/effective pairs. Each equip preview showed the new
maximum before the change was confirmed.

T7 behaved differently in RAM on each platform:

- **SNES.** Inside the battle the battle record's maximum was 327. After the
  level-up result it was 277, and in the next battle 346.
- **DS.** The battle record's maximum was 308 inside the levelling battle.
  The record committed level 15, base 262 and effective 327 during reward
  processing, as the contract predicted. Current HP was written later; after
  the result screens it equalled the battle-end value, 87.

All 29 played checkpoints match their declarations except one bag count
(`prediction-check.json` in the block directory).

## Conversions and returns

All conversions used the `source_inventory` profiles, slot 1 on both
platforms.

| Route | Immediate load | After the restore | Removal |
|---|---|---|---|
| SNES T1 → DS | 239 / 262 / 327 | 327 (inn) | 262 / 262 / 262 |
| SNES T6 → DS | 327 / 262 / 327 | 327 (inn) | — |
| DS T1 → SNES | 116 / 247 / 308 | 308 (Shelter) | 247 / 247 / 247 |
| DS T6 → SNES | 308 / 247 / 308 | 308 (Shelter) | — |
| Return to SNES (from SNES T1 → DS, after the inn) | 327 / 262 / 327 | — | 262 / 262 / 262 |
| Return to DS (from DS T1 → SNES, after the Shelter) | 308 / 247 / 308 | — | 247 / 247 / 247 |

- **T9, converted parity.** This passed on all four direct routes. The
  converter copies the effective-max field. In these native saves that field
  equals silver(base), so each destination had effective = silver(base) before
  and after the restore, and current equalled effective afterwards.
- **Returns.** Each return's immediate save equals the same platform's native
  restored save in every decoded Crono, Marle and Lucca field. Only gold and
  the bag counts declared for the route differ:
  - SNES gold is 4281 against 4331, because of the inn against the Shelter.
  - DS gold is 7344 against 7294.
  - Each removal equals the native removed save in all of Crono's HP fields.
- **Sidecar.** The return to DS applied the sidecar of the direct DS→SNES
  conversion, so the DS names came back full-width. It made eight
  restorations.
- **Offline checks.** The [transport cases](../../data/hp_accessory_transport_cases.json)
  pin all six output hashes, and the checker reproduced each output byte for
  byte.

## Failed predictions

- **SNES `+3F` before the menu.** The contract predicted that `+3F` would
  still hold the old effective value, 327. It held `05 04` (1029). The agent's
  own declaration had expected a battle-time value. Menu entry wrote 346, and
  every saved value was correct.
- **Shelter on DS T6 → SNES.** The agent declared that one Shelter would be
  consumed. Everyone was already at maximum, and the Shelter count stayed at 3.
  No value changed. Whether the game refuses a Shelter that would restore
  nothing was not tested further.

## Findings

- **SNES battle writeback.** After every SNES battle, `+3D` and `+3F..+40` hold
  battle-time bytes until menu entry. RAM checks of effective HP must be read
  after menu entry.
- **DS write order.** The DS level-up is committed before the battle-end current
  HP is written. For a few hundred frames the record mixes the new maximum with
  the pre-battle current.
- **Current above base.** With the earring on, current HP may exceed base after
  battle. Only removing the earring clamps it.
- **SNES save-point location.** Four SNES loads differ only in location bytes
  12–13 (12–14 for the start save). Each of those saves was made after the party
  re-entered 0x95.
  - As in the campaign record and the early-arc precedent, each case declares
    its own exact triples. They are fixture-specific observations, not
    normalization rules, and they remain an open finding.
- **Names from the SNES campaign.** The SNES campaign save names Crono `''`
  and Lucca `'   ca'`, and the conversions carried those names unchanged.
- **DS navigation in Denadoro.** In Denadoro 0x91 and 0x8E, the DS leader actor
  read (255, 255), so `rt route` and `rt nav` stopped. The party walked out with
  plain d-pad presses.

## Reloads

The [reload manifest](../../data/hp_accessory_reload_cases.json) has 38 cases.
The [report](../../data/hp_accessory_reload_validation.json) passes, and 376 of
398 regions are exact. The other regions match declared differences:

- The 18 DS character regions differ only by the eight reviewed triples,
  copied from the KO-growth manifest.
- The 4 SNES location regions match their per-case triples.

## Failed attempts

- **SNES equip save.** The first try used a token list missing one A, so no
  save was written. The save was redone.
- **SNES item menu.** The first A on the item list never opened the party
  panel. A second A did.
- **DS field menu.** X was ignored once during a fade. It was pressed again.
- **DS T8 battles.** T8 was declared with one battle but fought three, all
  without a level-up.

## Limits

- One wearer, one Silver Earring, bases 247 to 277. The Gold Earring and
  near-cap bases are not covered.
- SNES restores used Shelters and DS restores used the inn. Tonics and Mid
  Tonics were the only healing items, with no Elixir.
- Current HP after battles was not predicted.
- Player-state profiles preserve destination progression, location, keys and
  events. No new ownership follows from this block.
- Raw saves, captures, screenshots and helpers remain ignored under
  `local-data/runtime-probe/hp-accessory-20261001/`.

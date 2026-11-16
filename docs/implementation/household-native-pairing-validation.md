> Historical record: the fingerprint-bound experimental profile was retired on November 15, 2026; the campaign profiles supersede it.

# Household native pairing (CT-021 protocol A) — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This block exercised the fair household update natively on both platforms. SNES
won its first cat and made its first gate-enabled fair entry. DS continued from
its recorded count-1 save. All 20 gate-enabled updates matched the
[household formula](../../data/household_fair_update_evidence.json). Every
checkpoint passed a normal save and a fresh-process reload. These are native
controls only. They grant **no write ownership** and change no converter code
or profile. The [route record](../../data/household_native_pairing_runtime_validation.json)
lists every save, hash, prediction, draw, house check and failed attempt. All
runtime work used the [runtime harness](runtime-harness.md) from a shell,
without computer use.

## Starting saves

| Platform | Save | Save count | `52` | `53` | `5D` | `5F` |
|---|---|---|---|---|---|---|
| SNES | `native-growth-funded80.srm` | 24 | 80 | 0 | `01` | 200 |
| DS | `native-growth-game-saved.sav` | 12 | 0 | 1 | `81` | 97 |

## Formula and predictions

With `5D&80` set, the update draws R0 and R1. It consumes `c = R0 >> 6` food
when enough remains. The threshold is 2 for count 0 and otherwise ten times the
count. The count grows when the remaining food exceeds threshold + R1, and that
sum is then subtracted. Every entry had a formula prediction written before
input. From DS entry 4 and SNES entry 3 on, exact values were also written at
the reseed frame, before the draws. The SNES re-entry helper printed its exact
values only after the draw, so that printout does not count. Two earlier
index-based guesses were wrong, because of a misread DS address and an unknown
reseed. The route record keeps both.

| Platform | Entries | Before → after (`53`, `5F`) | Result |
|---|---|---|---|
| SNES | Cat prize | `5D` `01 → 81`; `52` 0, `53` 0, `5F` 200 unchanged | As declared |
| SNES | Gate-clear entry before the prize | No draws, no change | As declared |
| SNES | First gate-enabled entry (T 2) | (0, 200) → (1, 52); R0 153, R1 144 | Growth, match |
| SNES | Re-entry from the frozen save (T 10) | (1, 52) → (1, 49); R0 244, R1 128 | Match |
| SNES | Entries 3–13 (T 10) | (1, 49) → (1, 36) | 11 exact before-draw predictions, all matched; no growth |
| DS | Entries 1–3 (T 10) | (1, 97) → (1, 95) | Match |
| DS | Entries 4–6 (T 10) | (1, 95) → (1, 92) | Exact before-draw predictions matched |
| DS | Entry 7 (T 10) | (1, 92) → (2, 79); R0 214, R1 0 | Predicted growth, match |

Across the saves, the full 512-byte event deltas contain only `52` (the SNES
80-point fee), `53`, `5D` and `5F`.

## Random draws

- Both games use one 256-byte table, SNES `C0FE00`. DS main RAM holds
  byte-identical copies at `0x020556D4` and `0x021F0B00`.
- The SNES index is `7E01F8`. The handler at `C06D09` reads direct-page `$F8`.
  A per-frame WRAM diff found the page at `0x0100`. An early working note
  assumed `7E00F8`; that was wrong, and the rows it affected were recovered
  from WRAM snapshots.
- The DS index is the byte at `*(0x020708D4)+0x80C`.
- Draws use pre-increment: with index i, R0 is `T[i+1]` and R1 is `T[i+2]`.
  This held in all 19 entries where the index was logged.
- The index is reseeded when the fair map loads. On SNES this happens in the
  map-change frame, about 74 frames before the draws. On DS it happens about
  12 frames after map `05` appears. The household draws were the first draws
  after every reseed. The reseed source is unknown, so draws cannot be
  predicted from a save. The index is not stored in the save: after boot, SNES
  read 52 and DS read 0.
- In these DS sessions the live world coordinates were at `0x1DED84` and
  `0x1DED88`. The documented `0x1DEE04` read 0. This is not generalized to
  other states.

## House displays

Crono's kitchen showed the family cat and the won cat. Crono's room showed one
extra cat at count 1, on both platforms. At DS count 2 a second extra cat
appeared once the party moved off the stairs. The bowl read 96 and 79 (DS
grams) and 52 and 49 (SNES ounces), matching `5F`.

## Saves and reloads

Five normal saves were frozen and freshly reloaded. The DS save counts were 13
and 14; the SNES save counts were 25, 26 and 27. The
[reload manifest](../../data/household_native_pairing_reload_cases.json) has one
case per save. All cases [pass](../../data/household_native_pairing_reload_validation.json):
50 of 52 regions are exact. The two DS character regions differ only by the
eight reviewed opaque triples. Those triples are copied from
`data/fair_household_reload_cases.json`, and no mask is widened.

## Failed attempts

- The first SNES skull game was lost, so the fee was spent without a prize and
  no save was made. A fresh session of the same input save replayed the
  identical route inputs and then won.
- Several world-map A presses did not enter a location. Leene Square needs
  pixel row 28, where the place label shows.
- Some menu presses during screen transitions did not register. One bowl
  interaction needed a second press.
- Some read-only probes used the wrong address. The corrected rows are noted in
  the route record.

## Remaining

- Count 3, the empty-bowl loss branch and SNES threshold-10 growth are now
  covered by the [household extension](household-extension-validation.md).
- Count 16, and the consumers of the normal ending.
- Raw saves, captures, screenshots and tools remain ignored under `local-data/`.

> Historical record: the fingerprint-bound experimental profile was retired on November 15, 2026; the campaign profiles supersede it.

# Household extension (CT-021) — September 30, 2026

[Evidence guide](evidence-guide.md) · [Protocol A](household-native-pairing-validation.md) · [Current project status](../overview/project-status.md)

This block continued the protocol A household saves natively on both platforms.
It observed count 3, SNES growth at threshold 10, the first empty bowl and the
loss of a cat. Every fair entry printed and logged its R0, R1, c, T, count and
food at the reseed frame, before the draws. All 82 gate-enabled updates matched
the [household formula](../../data/household_fair_update_evidence.json), and
every checkpoint passed a normal save and a fresh-process reload. These are
native controls only. They grant **no write ownership** and change no converter
code or profile. The [route record](../../data/household_extension_runtime_validation.json)
lists every save, hash, prediction, draw, house check and failed attempt. All
runtime work used the [runtime harness](runtime-harness.md) from a shell.

## Starting saves

| Platform | Save (protocol A) | Save count | `53` | `5D` | `5F` |
|---|---|---|---|---|---|
| DS | `ds-growth2-saved.sav` | 14 | 2 | `81` | 79 |
| SNES | `snes-extra-saved.srm` | 27 | 1 | `81` | 36 |

## Empty-bowl prediction

The bytecode was read before any entry of this block (script `005`, span
`0x3A1`–`0x46F`). After the consumption step, `0x443`–`0x452` decrement the
count when food is 0, T > R1 and the count is not 0. The growth test at
`0x457` then fails, because 0 is not above T + R1. The stated prediction:

- An empty bowl with R1 < T makes one household cat leave. `53` falls by one,
  food stays 0 and `5D` is untouched.
- An empty bowl with R1 ≥ T changes nothing.
- Food 1 or 2 with c above the food is left unchanged and cannot cause a loss.
- Count 0 never falls.

Both platforms behaved as predicted.

## Results

| Platform | Entries | Before → after (`53`, `5F`) | Result |
|---|---|---|---|
| DS | 1–23 (T 20; entry 15 failed) | (2, 79) → (2, 39) | 22 updates, no growth |
| DS | 24: index 26, R0 117, R1 17 | (2, 39) → (3, 1) | Growth; food 38 > 37, a one-point margin |
| DS | 25: index 15, R1 160 | (3, 1) → (3, 0) | First empty bowl; R1 ≥ 30, no loss |
| DS | 26–39 (T 30) | (3, 0) → (3, 0) | Empty bowl, no loss |
| DS | 40: index 7, R1 0 | (3, 0) → (2, 0) | **Loss**; R1 0 < T 30 |
| SNES | 1–6 (T 10) | (1, 36) → (1, 23) | No growth |
| SNES | 7: index 7, R0 214, R1 0 | (1, 23) → (2, 10) | **Threshold-10 growth** |
| SNES | 8–12 (T 20) | (2, 10) → (2, 2) | Growth impossible (food ≤ 20) |
| SNES | 13: index 24, R0 154, R1 99 | (2, 2) → (2, 0) | First empty bowl; R1 ≥ 20, no loss |
| SNES | 14–42 (T 20) | (2, 0) → (2, 0) | Empty bowl, no loss |
| SNES | 43: index 26, R1 17 | (2, 0) → (1, 0) | **Loss**; R1 17 < T 20 |

Only `53` and `5F` changed in the saved event regions between checkpoints. The
other slots were unchanged.

## Random draws

- **DS reseed clock.** The reseed index was (harness frame − 8) mod 60 in all
  39 DS updates of this block and in protocol A DS entries 5–7. The reseed
  follows the end of the entering `a:4` press by 62 frames. The game counter
  behind it was not located.
- **SNES reseed clock.** The index equalled WRAM `7E0400` at the reseed frame.
  It also equalled `7E0400` read right after the entering A press, plus 17,
  mod 60. Both held in all 40 entries that logged it. `7E0400` is a 0–59 frame
  counter. Harness frames do not map to it directly.
- **Reachable draws.** Every index observed on either platform was 0–59, so
  only 60 (R0, R1) pairs occur. R1 < 20 appears only at index 7 (R1 0), 16
  (R1 7) and 26 (R1 17). Losses and growth at high thresholds therefore depend
  on the entry phase.
- **Two timed entries.** The plain DS loop stepped the index by +8 per entry
  and could not reach 7, 16 or 26. After entry 22, one ordinary world-map wait
  was chosen from the clock model to reach index 26 (DS entry 24). SNES
  entries 14–42 did not reach those indices either, so SNES entry 43 used the
  same kind of wait. Each wait and its forecast were logged before A. All other
  entries, including the DS loss and the SNES growth, came from the plain loop.
- **Forecasts made before input.** The forecasts for DS entries 24–40 and SNES
  entry 43 held. The first DS wait (entry 23) was misplaced, so its forecast
  failed. A SNES plain-loop forecast held for entries 17–19 but failed from
  entry 20, because the index steps (−7 or −10) do not strictly alternate.
- On SNES the two draws sometimes fell in consecutive frames.

## House displays

| Platform | State | Crono's room | Bowl |
|---|---|---|---|
| DS | count 3, food 1 | Three extra cats: on the bed, by the railing and a new one beside Clone | "Grams of cat food: 1." |
| DS | count 2, food 0, after the loss | Two extra cats; the cat beside Clone is gone | "Grams of cat food: 0." |
| SNES | count 2, food 10 | Two extra cats (bed, railing) | "10 ounces of cat food." |
| SNES | count 1, food 0, after the loss | One extra cat (bed); the railing cat is gone | "0 ounces of cat food." |

The kitchen showed the family cat and the won cat in every check.

## Saves and reloads

Six normal saves were frozen and freshly reloaded. The DS save counts were 15,
16 and 17; the SNES save counts were 28, 29 and 30. The
[reload manifest](../../data/household_extension_reload_cases.json) has one case
per save, checked against its first fresh reload. All cases
[pass](../../data/household_extension_reload_validation.json): 60 of 63 regions
are exact. The three DS character regions differ only by the eight reviewed
triples. Those triples are copied from
`data/household_native_pairing_reload_cases.json`, and no mask is widened. The
second fresh reloads of the DS count-3 and SNES count-2 saves (`ds-03`,
`snes-03`) matched in the same way. They are not separate cases.

## Failed attempts

- DS entry 15 was not a fair entry. The loop restarted without its south exit,
  so A was pressed inside the fair. The printed values came from an in-fair
  draw, not a reseed.
- The DS entry 23 wait was placed before the walk-up, so the forecast index 7
  became 43. The prediction logged at the reseed still matched.
- SNES entry 1 first tried from column 52, where up is blocked.
- The recording tool first flagged SNES entry 3 as a mismatch, because its two
  draws were in consecutive frames. The declared values were exact.
- SNES entry 42 was stopped between its reseed and its draws, then finished
  with the loop's own commands. The emulator advances only on commanded steps.
- Some world-map and house moves were blocked or went down the stairs. The
  route record lists them.

## Remaining

- Food 1 or 2 with c above the food (no consumption while nonzero) was not
  observed. Both bowls went straight from 1 or 2 to 0.
- Count 4 and above, count 16, a fall from count 1 to 0 and the consumers of
  the normal ending.
- Converted household saves played through an update: covered by
  [household transport](household-transport-validation.md) (protocols B and C).
- The DS counter behind the reseed.
- Raw saves, captures, screenshots and tools remain ignored under `local-data/`.

> Historical record: `chrono_trigger.ds.household_experimental`, `chrono_trigger.snes.household_experimental` was retired on November 15, 2026; the campaign profiles supersede it.

# Household transport validation

[Evidence guide](evidence-guide.md) · [Runtime harness](runtime-harness.md) · [Fair history](fair-history-validation.md)

Status (September 30, 2026): protocols B and C pass for the recorded families,
including actual game-written returns in both platform orders. The native pairing
(protocol A) is recorded separately by its own block.

The experimental profiles `chrono_trigger.ds.household_experimental` and
`chrono_trigger.snes.household_experimental` write events `53/5D/5E/5F` (extra
cats, prize dolls and won cat, clones, Cat Food) together, and only between the six
recorded native early-fair world saves in the
[household model](../../data/household_transport_model.json). This block checks
that the games accept the converted households: the house displays, the fair
entry update, a repeat prize at the food cap, and normal saves with fresh reloads.
The complete record, with hashes, is in
[`household_runtime_validation.json`](../../data/household_runtime_validation.json).

## Method

- Conversions use the public CLI with `--on-lossy fail --sidecar off`. All four
  [file cases](../../data/household_transport_cases.json) pass, and each output
  changes only the expected household bytes in the 512-byte event buffer.
- Play uses ordinary input through the harness. Memory is only read. Each
  checkpoint is a world-map save, `rt freeze` and a fresh-process `rt reload`.
- Fair-entry expectations were written before each enabled entry. Boot, save
  and house expectations for B-fwd, B-rev, C-rev and the B returns were recorded
  together with their results, against the protocol in the consumer evidence.
  The fair-entry expectation
  is the [update formula](../../data/household_fair_update_evidence.json): with
  the won cat (`5D&80`), `c = R0 >> 6`, `food1 = food - c`, `T = 2` for count 0
  or `10 × count`, and growth if and only if `food1 > T + R1` and the count is below 16. The
  zero-food decrement branch was not exercised.
- The draws come from the ROM table at the RNG index plus one and plus two. The
  index is SNES `7E01F8` (the event interpreter runs with direct page `0100`)
  and DS byte `game+0x80C`. This block located the SNES address by a per-frame
  WRAM diff; protocol A found the same address independently. DS reseeds the
  index 12 frames before the household draws, which allows a prediction before
  the draw.

## Protocol B: food at the cap, no won cat

| Route | Converted bytes | House | Fair entry | Repeat 40-point win |
|---|---|---|---|---|
| SNES food200-cap → DS precat | `5F` 12 → 200 | Family cat only, no bed cat, bowl 200 | No draw, unchanged | 90 → 50 points, food stays 200 |
| DS foodcap-200 → SNES pre80 | `5F` 12 → 200 | Family cat only, no bed cat, bowl 200 | Unchanged | 90 → 50 points, food stays 200 |

Both 22-cue mimic games were won by the leader, Crono, and show the prize
dialogue. The tent's food local reads 200, which is the transferred byte.
After each game, the only change anywhere in the event buffer is the fee.

## Protocol C: won cat present

| Route | Converted bytes | House | First fair entry |
|---|---|---|---|
| DS native-growth → SNES pre80 | `53` 0 → 1, `5D` 01 → 81, `5F` 12 → 97 | Two cats downstairs, cat on the bed, bowl 97 | R0 220 (c 3), R1 205: 97 → 94, no growth (draws derived after the fact) |
| SNES native-won-cat → DS precat | `5D` 01 → 81, `5F` 12 → 32 | Two cats downstairs, no bed cat, bowl 32 | Predicted at reseed: R0 202, R1 238 → 29. Observed 29 |

Fifteen more SNES entries all match the formula. Before entry 6 we projected
that the pre-draw index would rise by three with each identical re-entry.
Entries 6–14 matched that projection exactly. Entry 15 broke the pattern.
Entry 16 grew the population from 1 to 2 and took food from 68 to 11
(`R1 = 46`); this was checked after the fact. A fresh reload of that save shows
two extra cats and "11 ounces of cat food."

## Actual returns

Only the immediate game-written saves are still members of recorded families.
After a fair entry, saves change bound location history (SNES `5E3/5E4/5FA/5FF–601`,
DS saved locals and location), or they change points. The planner correctly
rejects those saves as sources. Each return uses the contrasting recorded template,
because the original source already holds the same household.

| Return | Bytes | Result |
|---|---|---|
| DS game-written (B) → SNES pre80 | `5F` 12 → 200 | Entry unchanged; saves and reloads exact |
| SNES game-written (B) → DS precat | `5F` 12 → 200 | Entry unchanged; saves and reloads pass |
| SNES game-written (C) → DS precat | 1/81/01/97 | Predicted at reseed: growth to count 2, food 2. Observed exactly |
| DS game-written (C) → SNES pre80 | 0/81/01/32 | R0 125, R1 235: 32 → 31, formula match (after the fact) |

File-only round trips onto the original sources leave the household unchanged.

## Reload checks

The [reload manifest](../../data/household_reload_cases.json) contains 17
fresh-process reloads, and all of them [pass](../../data/household_reload_validation.json).
That is 170 exact regions plus 8 DS character regions. Each of the 8 DS
character regions differs only by the eight triples already reviewed in the earlier fair-resource and
character manifests.

```sh
uv run python -m saveconv.games.chrono_trigger.transport_validation \
  data/household_transport_cases.json --output local-data/household-file-check.json
uv run python -m saveconv.games.chrono_trigger.runtime_validation \
  data/household_reload_cases.json --output local-data/household-reload-check.json
```

## Qualifications

- Only the recorded families and their immediate game-written saves are admitted.
  Arbitrary saves are rejected by design.
- Coverage is limited to Crono as leader and the repeat 40-point prize. It does
  not include first prizes, the 80-point game, the Clone exchange, population
  16, endings or trial replays.
- Fresh boots reset the draw index on both platforms, so converted updates are checked against
  the formula rather than against paired native draws.
- Cat identities in the house screenshots are inferred from the counts.
- Navigation corrections and watcher mislabels are listed in the record. There
  were no losses, refused freezes or failed reloads.

Raw saves, captures, screenshots and helper scripts stay in ignored
`local-data/runtime-probe/ct021-converted-household-20260930/`.

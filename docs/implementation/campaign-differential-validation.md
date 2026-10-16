# Campaign story transport: T1 differential

October 16, 2026. Milestones M2 to M4 in [project-completion.md](../../plans/project-completion.md);
tier T1 in [process.md](../../plans/process.md).

## What was checked

[`data/sample_corpus.json`](../../data/sample_corpus.json) lists 39 paired native
points (counters `03` through `6C`) and 6 SNES-only saves (`6C` through `7B`). 27
pairs are world saves on both platforms. Each pair comes from two independent
playthroughs.

[`test_campaign_differential.py`](../../tests/games/chrono_trigger/test_campaign_differential.py)
runs the `campaign_experimental` profiles through the real conversion pipeline:

- every world pair in both directions, onto the earliest and the latest native
  template of the other platform (108 conversions);
- the output must carry the source's events (excluded events aside), location
  tuples, roster, joined mask and keys, and pass the world-save test;
- on DS output, the derived join and era bytes `0xD5A 0xD5B 0x20AE 0x20AC 0x2138
  0x2166` must equal the native DS save at the same story point;
- round trips SNES → DS → SNES and DS → SNES → DS restore the story record, the
  ordinary item multiset and every character record;
- the native pairs' own event differences must match the recorded
  [differential](../../data/campaign_differential.json).

All 201 checks pass. Sources past `6C` are refused until paired saves extend the corpus.

## Findings

- Native SNES and DS saves at the same point differ only in their own route
  history: chests, fair choices, Arris and Factory console routes, the Proto Dome
  choice and scene latches. From `5A` through `6C` every pair differs at the same
  8 indices, all set early. The Tata, summit, Hero Medal, Bent Hilt and Melchior
  transitions add no platform difference.
- The DS join bytes follow the bit-reversed joined mask. `0xD5A` also holds Lucca's
  bit from the opening, `0xD5B` only Crono's and Marle's, and `0x20AC` only
  Robo's.
- `0x2138` bits 1 and 2 (600 A.D. and 2300 A.D. reached) and `0x2166` bits 0–2
  step at counters `12` and `33`. `0x2138` bit 0 follows the End of Time arrival
  flag `0x0A8&40`. Bits for later eras have no paired DS evidence yet.
- SNES bag order is not preserved; the item multiset is. The existing
  source-inventory profile already sorted the bag this way.

## Not verified

- Gameplay: no converted output has been booted (T2, milestone M5).
- Field and save-point saves: they are refused (M6).
- Anything past `6C`: there are no paired saves there yet, so such sources are
  refused (M2).
- DS `0x2056..0x205D` holds a second set of world coordinates that changes at
  Heckran and the summit. It is template-owned and unexplained (M8).
- SNES `0x803..0x815` (Epoch state) is template-owned and undecoded. It will
  matter once the Epoch is obtained.

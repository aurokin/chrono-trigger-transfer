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

## Public SNES saves

Two public SNES collections from fantasyanime.com were added as unpaired corpus
entries: 76 non-empty slots at 42 story counters from `08` through `D6`, the final
battle. 47 are campaign world saves. They pair with DS saves at the same counters
as those arrive (M2). Every unpaired SNES world save up to `6C` converts to DS and
carries its story record; later ones are refused by the counter gate.

One playthrough keeps the prison countdown `0x197` at `01` on all 22 of its
world-map saves from `33` to `D5`. The campaign world-save rule therefore pins only
the save-point and song latches (`0x1CF`, `0x1ED`) and carries `0x197` like any other
event. The story-crossing profiles keep their stricter rule.

## First load smoke (T2)

One converted output was booted on October 16. The source was the native SNES
Melchior world save (`6C`, Save34) and the template was the native DS pre-fair
save (`03`), so the template is 105 story steps behind. The harness session
`local-data/runtime-probe/t2-smoke-20261016/ds-mel6C` used the qualified melonDS
DS core.

- Boot and load succeeded. Events, all three locations, roster/joined mask,
  inventory, gold, names, techs and locals matched RAM exactly after load.
- The character buffer differed only at eight opaque saved bytes that became
  zero. Native DS reloads show the same eight-byte pattern
  ([native DS Hilt](native-bent-hilt-ds-validation.md#fresh-reload-and-actual-scene)).
- The 1000 A.D. world map rendered with the source party, and a left press moved
  the party from world x 87 to 84.

No in-game save or fresh reload was exercised in that first run.

## Load smoke across the corpus (T2)

[`scripts/campaign_smoke.py`](../../scripts/campaign_smoke.py) then ran every distinct
corpus world-save point (17 counters, `03` to `6C`) in both directions onto the
earliest template. All 34 cases pass
([results](../../data/campaign_smoke_results.json)):

- the loaded RAM matches the converted slot in every region (DS: only the eight
  load-zeroed opaque character bytes differ, as on native saves);
- the party moves on the world map;
- the in-game save writes the slot;
- a fresh-process reload matches the saved slot in every region.

On SNES every region is exact at boot and after reload. Story consumers (that a
boss stays defeated, that a door stays open) are not exercised by T2.

## Not verified

- Story consumers beyond load, movement, save and reload.
- Field and save-point saves: they are refused (M6).
- Anything past `6C`: there are no paired saves there yet, so such sources are
  refused (M2).
- DS `0x2056..0x205D` holds a second set of world coordinates that changes at
  Heckran and the summit. It is template-owned and unexplained (M8).
- SNES `0x803..0x815` (Epoch state) is template-owned and undecoded. It will
  matter once the Epoch is obtained.

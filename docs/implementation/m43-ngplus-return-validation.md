# M43 New Game+ return (FIX-NGPLUS)

November 20, 2026. Machine-readable record:
[m43_ngplus_return_validation.json](../../data/m43_ngplus_return_validation.json).

**Finding.** A save converted to the other version, finished there and continued into
New Game+ was refused with its own restoration file ("It belongs to a different save or
slot"): New Game+ restarts the play clock, and the lineage guard required every recorded
marker to be at least its exported value ([M43 LONG-DS](m43-play-long-ds-validation.md)).
**Decision (lead):** New Game+ continues the same playthrough; such a return binds and
gets back what is still valid in the new cycle.

## What New Game+ does (native evidence)

Pairs: SNES M13 `c2-snes8 → c2-snes10`, DS `c1-ds2 → c1-ds3`, DS `c3-ds` clear data →
New Game+, M43 ending → New Game+. Both platforms restart the clock, reset gold, clear the
Blackbird stash, keep every character's EXP and move worn gear to the bag. SNES restarts
the save count at 1; DS keeps it. The DS start (ARM9 `0x02029C28`) clears the event buffer
(`0x02029CB8`), so DS-only chests and `1FA&09` go too, stores `1FB=45`, resets the cycle
regions (`ds_cycle.start_values`) and removes every bag entry whose ROM item record has
flag `0x10` (`0x02029F38`). Among DS-only items that is `0x401C..0x4020` and
`0x5019..0x5024`; native `c3-ds` lost exactly its five such items. Registries, bestiary,
Extras and the clear count persist.

A new cycle is recognised by event `0x1CF&10`, set by each start and held by every
later-cycle corpus save. It does not number cycles; no SNES cycle counter is known.

## Rule

The exported slot's latch is read from the file's story ancestor (every SNES/DS file
since schema 2). **A first-cycle export returning with the latch set began New Game+
since the export:** the clock, and on an SNES return the save count, may be lower; EXP
may not; game, direction and slot checks are unchanged. Otherwise a lower clock still
refuses, including a file without a readable ancestor. A file written during New Game+
whose save now has a lower clock refuses with its own reason: a later cycle and another
save look the same (open decision).

Across a new cycle (the same signal applies when the clock did not regress):

| Captured | Result |
|---|---|
| Play time, gold | left out: New Game+ resets them |
| DS-only items flagged `0x10` | left out: the DS start removes them |
| Other DS-only items, names, SNES save count, SNES bag order | as within a cycle |
| DS-only worn gear | to the bag, never re-equipped |
| Blackbird stash piece | left out (stash cleared); to the bag if confiscated at export |
| Minimap, area registry, Arena, DS areas, DS-only events | left out; the campaign writes the start values even onto a marked template |
| Registries, bestiary, Extras, clear count | merged/restored as within a cycle |
| Story ancestor | latch only; the keep-story delta reports `not_applicable` |

The DS history decision uses the capture's own latch (story origin) against the
output's, so a keep-destination-story return onto a first-cycle DS save still merges.
Each left-out row starts "captured in another New Game+ cycle"; the summary adds "N values
were left out because this save started New Game+ after that conversion, and the new
cycle resets them."

## Results

| Lineage | Before | After |
|---|---|---|
| SNES origin, M43: DS New Game+ (timer 162) → SNES 6C template | exit 2 | exit 0; SNES bag order restored, as for the ending save |
| DS origin, M13 case 2: SNES New Game+ (timer 114) → DS 22851 | exit 2 | exit 0; 43 restored, 10 left out by name |
| M13 case 1 file (written in New Game+) ← case 2's New Game+ save | refused | refused: "written during a New Game+ cycle" |
| M43 file ← early first-cycle DS save | refused | refused: not a continuation |

Against `c3-ds` (the same DS save played natively into New Game+), the DS-origin output
matches every DS-only region and event, `1FB=45`, `2129`, the stash, the 33-entry DS-only
bag and the absence of worn DS-only gear; it differs in the clear count (2 vs 3: the
ending was played on SNES) and events `060/14C/1EE`. 362 slot bytes differ in all, against
2,024 for the earlier return without the file.

**T3.** The returned SNES save (`77d6af9c`) booted with all ten regions exact on the
1000 A.D. world map at counter 03, walked, showed Crono level 54 (EXP 310455) in starter
gear with the carried bag, saved to slot 1 (count 99 → 100), and reloaded fresh with all
regions exact (`t3-snes-ngplus`, UDP 56040).

**Release check.** 944 cases and 41 manifests pass, none unavailable, complete; no
frozen case changed.

**Not verified.** A file written during New Game+ returning from a later cycle (refuses);
DS-side play of the returned DS save; keep-story and stash cases across a cycle (unit
tests only).

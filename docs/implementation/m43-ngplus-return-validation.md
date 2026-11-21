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
may not; game, direction and slot checks are unchanged. **A file written during New
Game+ whose save has the latch and a lower clock is read the same way** (owner's decision,
November 21): the latch does not number cycles, continued play never lowers the clock, and
EXP must still not decrease. Otherwise a lower clock still refuses, including a file
without a readable ancestor.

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
| M13 case 1 file (written in New Game+, timer 122) ← case 2's New Game+ save (timer 114, EXP not lower) | refused | exit 0 as a later cycle; 8 restored, 3 left out by name |
| M13 case 1 file ← M43 SNES New Game+ save (lower EXP) | refused | refused: not a continuation |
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

**Not verified.** A file written during New Game+ returning from a true later cycle (no such
save exists; the M13 pair above is a stand-in and its output was not played);
DS-side play of the case 2 returned DS save; keep-story and stash cases across a cycle (unit tests only).

<a id="finished-game-extras"></a>
## Finished-game Extras (FIX-NGPLUS-2, November 21)

**Finding.** The [M43 SNES lineage](m43-play-long-snes-validation.md)'s New Game+ save
returned with DS Extras `20AC..20B1 = 08 00 1F 00 00 00` and clear count 0: the
destination's own, below the same lineage's `D6` return (`F8 03 7F …`). The movie and join
rules read the current counter and joined mask, which New Game+ restarts.

**What the DS writes.** Every ending runs ov6 `0x02122AC4`: Extras bits `0x10..0x16`
(`20B0&7F`), then the cleared bit `0x0F` (`20AF&80`); from the second clear also
`0x17..0x1E` (`20B0&80`, `20B1&7F`). It sets the ending's bit in `20F6..20F7`, fills the
music list `20B2..20BA` with FF and adds one to the clear count `D54` (cap 99). Movies 10/11
(`20AC&06`) play only for endings 1 and 13. The completion-data save is the last save plus
this history and `1FB|=45`; New Game+ changes none of it. The native pair (`relay9-1da-lv54 →
relay9-ending-clear → checkpoint-ngplus`) and all 21 finished corpus DS saves agree.

**Rule.** A source holding `1CF&10` proves a finished game, so for every DS profile, with or
without a file, the output ORs in the bits every ending sets, the main-path movies and joins
(`20AC&F8`, `20AD&03`, `20AE&3F`) and a clear count of at least 1. With a bound file the count
is at least the captured count + 1 when the exported first-cycle slot had no clear
(`1FB&45` clear). Otherwise New Game+ could start from the captured clear itself, as in M13
case 2 (count 2, native 3). Second-clear bits need two proven clears. The endings log, ending
movies, Magus's entry (`20AE&40`) and Extras viewer state stay the destination's. The summary
says so in a `Note:` line, and its kept line reads "Extras beyond the finished game's".
The Dojo tech list (`20BB..20C9`) follows the same main-path rule (lead, on review): a join
registers the member's learned techs and New Game+ restarts the joined mask, so the
transported single techs of Crono..Ayla are registered. In the M43 return the list went from
41 bits to 60; the `D6` return holds 68, the difference being Magus's eight. The main-path
bits assume the first completion ran the whole story; an ending reached early through the
End of Time bucket would be credited with movies and joins it did not pass (accepted).

| `20AC..20B1`, music, endings, `D54` | Before | After |
|---|---|---|
| New Game+ return (file) | `08 00 1F 00 00 00`, partial, `00`, 0 | `F8 03 3F 80 7F 00`, all FF, `00`, 1 |
| New Game+, first trip onto 6C | same as the destination | same as the return |
| `D6` return | `F8 03 7F 00 00 00` | byte-identical |
| DS-played New Game+ | `FA 03 7F 80 7F 00`, all FF, `01`, 1 | |

**T3** (`fix-ngplus2/t3-ds-*`, UDP 56040–56043). The fixed return booted on the 1000 A.D.
map: every region was exact except the eight character bytes the DS clears on load. Crono was
Lv 53 with the carried bag; the party walked, saved (count 1 → 2, Extras kept) and reloaded
the same way. Its Extras listed Theater 001–008, Art Gallery 001–005 (006–012 not viewed), Wedding
Ceremony and the seven sketches, and all 69 Music Box tracks. Ending Log, Treasure Atlas,
Theater 009 and Gallery 013–015 and 024–030 showed `???`. The DS-played save also showed Ending Log, Treasure Atlas,
Theater 009 "What Comes to Pass" and Gallery 014. Probe copies placed the remaining gates:
`20F6` (any ending) opens Ending Log and `20F8` opens Treasure Atlas. ov9 fills `20F8` and
Gallery 008–015 from item and collection checks when Extras opens. The title shows no New
Game+ entry: the file gate stays opt-in (`--unlock-new-game-plus`).

**Release check.** 944 cases pass, complete; no frozen case changed (no SNES → DS case has a
New Game+ source). DS → SNES needs no mirror: the SNES carries only the latch across cycles.
**Not verified:** the byte behind the post-ending Vortex notice; finishing again on DS from
a converted save; keep-story New Game+ in game; early (bucket) endings, where the main-path
bits rest on the lead's rule.

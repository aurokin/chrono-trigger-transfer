# M18 late pairs, converted and played

October 23, 2026. [Play records](../../data/playthrough_results.json) (`M18 #1`–`#10`),
[load smoke](../../data/campaign_smoke_results.json) (`m18_late_pairs`) and the
[lead's checks](../../data/m18_late_play_validation.json). Sessions and saves stay
under ignored `local-data/runtime-probe/t3-late-20261023/`. Questions:
[playthroughs.md](../../plans/playthroughs.md#m18-late-pairs-converted-and-played).

**T2.** All twelve M15 pairs (`6F`–`D6`) smoke in both directions onto the earliest
native template of the target platform, and `D6` also onto the same-counter native
template: 26 of 26 pass (load equals the slot, the party moves, the game saves, a fresh
reload equals that save; DS keeps its documented load rewrites).

**T3.** Ten converted late saves were played to the next story point, saved in game,
reloaded fresh and converted back onto their source:

| # | Source | Played on | Reached | Notes |
|---|---|---|---|---|
| 1 | DS `7B` | SNES | `7E` | Nizbel; Ayla leaves, Lucca returns |
| 2 | DS `88` | SNES | `8D` | Magus's Castle, Magus, Lavos dream, Ioka |
| 3 | DS `9F` | SNES | `AB` | Zeal, Mammon Machine, Golem loss, exile; return equals native DS `AB` story |
| 4 | DS `AB` | SNES | `BD` | Mt. Woe, Gaia, Ruby Knife, Dalton; save count 110 clamps to 99 on DS (documented), sidecar restores it |
| 5 | DS `BD` | SNES | `CF` | Ocean Palace, Crono's death, confiscation |
| 6 | DS `CF` | SNES | `D3` | Gear recovery exact: 12 pieces, 40 stacks, 45,233 G |
| 7 | DS `D3` | SNES | `D5` | Death Peak, three Spawns, Crono revived |
| 8 | DS `D5` | SNES | `D5` | Cyrus's grave; Masamune upgraded |
| 9 | SNES `CF` | DS (late template) | `D3` | Gear recovery exact; movie log and DS history intact |
| 10 | SNES `D5` | DS (late template) | `D5` | Cyrus's grave; flags match native DS |

Every story scene, fight, reward, party change and exit matched native records or
controls. The lead re-read every end and returned save: hashes and checksums match the
testers' records, every counter is as reported, and each returned slot's 512 event bytes
equal the end save's except the Blackbird stash `0x0BB`–`0x0C6` (each platform's own
item encoding) and, on #8 and #10, the DS-only cycle marker `0x1FB`. No converter
defect was found; the converter is unchanged.

**Harness fix.** Late DS files (seen at `AB`, `CF`, `D3`, `D6`, native and converted)
open "Load this file?" after the default boot's Yes input, so the prompt waits on No.
`boot` now answers it (Left, A) when the default sequence leaves the slot unloaded, and
checks again. Played on the native `D6` save (second attempt loads) and an early save
(first attempt loads).

**Not verified.** Native replays of the same routes with the same inputs; DS-only items
in a converted bag; long play after the return legs; the meaning of DS `0x2137` (kept
from the source in #6), SNES/DS `0x1D1` (#1) and one DS scene local `0x22` (#10);
Lucca's 1 HP drift after Dalton in #6.

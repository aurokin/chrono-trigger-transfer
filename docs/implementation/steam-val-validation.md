# Steam native qualification — STEAM-VAL

October 27, 2026. **Partial qualification; no gates widened.** The
[derived record](../../data/steam_val.json) contains hashes, source/template pairs,
selected-slot identities, loader differences, screenshots, commands and cleanup.
Private evidence is retained under `local-data/runtime-probe/pending-20261025/steam-val/`
and herb `~/workspace/ct-m37/val-20261027/`. No converter code changed.

| Gate | Qualification | Evidence and remaining requirement |
| --- | --- | --- |
| Late C3/D6 | **Fail; closed** | C3 teleporter/save/fresh reload passes both directions. D6 point saving and corridor movement pass both directions; the next boss/ending consumer was not played. Diagnostic counter/cycle/port exceptions and context-dependent locals do not qualify broader admission. |
| NG+ | **Fail; closed** | Converted title/start/world-save/fresh-reload checks pass on both platforms. Completed native DS reverse still refuses locals; ending-exit, clear-save cancel/accept, second-ending increments and full reset/gear/roster checks remain. |
| Arena | **Fail; closed** | First-cycle EOT acquisition/training persists and fresh-loads. Export refuses unowned locals and Arena consumables, so no native Steam/sidecar return was qualified. |

**Late field points work within the tested histories.** Steam→DS C3 saves at
`(10,23)` after the native `194→14E→194` teleporter round trip; DS→Steam repeats
it at `(9,23)`, saves and fresh-loads on herb. The Steam post-consumer save is
manual slot 2, not the initial slot 1. D6 saves after walking north and returning:
DS `(11,60)`, Steam `(11,59)`. DS fine positioning to `y60.996` was needed;
navigation ending near `60.12` was outside the active point. Both fresh-load.
C3/D6 save counts were already capped at 99; rewritten saves, field identity and
fresh processes establish the saves. No final battle or ending was exercised.

**B4 passes unchanged.** Output SHA-256 `6e889226…b6062c` saves normally at actual
`(34,27)`, count `96→97`, and fresh-loads. Ten mapped regions are exact; only the
eight known opaque character clears remain. This confirms STEAM-FIX's correction
of the earlier off-point refusal. C3 DS loading clears local word 6 (`9F/F4→0`);
D6 clears word 13 (`1→0`) while Steam retains it. Tertiary loader refreshes and
initial word 255 clears are recorded separately. These observations establish
no additional write ownership.

**NG+ latch/count transport survives the tested consumers.** Completed Steam
`29_dreamsend` converted to DS offers title New Game+, starts through Mother and
the naming screens, then saves/fresh-loads on the world map: counter `03`, events
`1CF/1FB=10/45`, latch `1`, ending count `1`, Crono level 61 and 400G. Steam X01
converted to DS moves, saves and fresh-loads with ending count `2` and latch `1`.
Native DS `c1-ds3/ngplus-world` converted onto X01 loads, saves and fresh-loads
on herb, then starts title New Game+ and reaches another world save/fresh reload:
counter `03`, events `10/45`, latch `1`, ending count `1`, retained Steam template
generation `2`, Crono level 53 and 400G. Generation and ending count remain
independent. The private `map_ds_title` preview used an already-unlocked
`common.bin`; native locked-to-unlocked acceptance remains unverified. No
production global installer exists. Full reset behavior and a second ending
were not checked.

**Arena's native prerequisite is now real, but export is blocked.** Entering
through actual first-cycle EOT `(27,16)` allowed recordkeeping. A Flame Smidge
(1500 HP, trust 15, zero wins) trained in the Middle Ages using Slops. Returning
to EOT and saving `24→25` produced SHA-256 `11ae4b21…7148`, 38 nonzero record
bytes and training timestamps `16044/16644`, with 523 seconds remaining.
Fresh loading and re-entering Arena displays the same monster HP/wins. The
training countdown UI was not inspected. Stock export to the native Steam EOT
template refuses field locals; isolated inventory validation independently
refuses the seven remaining Arena consumables. Neither guard was bypassed.
An eligible native save followed by a bound Steam/DS return onto a different
monster remains necessary.

**Cleanup verified.** All 13 owned DS sessions and the native game/input daemon
are stopped. Every test save is retained; herb evidence was copied locally with
matching archive hashes. The complete prefix restores hash-exactly
(`5378581e…ef7ff2f`, 27 files). Original Steam PID 98468 remains alive, OFFLINE,
Cloud ON. No account/update/online prompt appeared. T0 passes: ruff, types,
complexity, **4,449/5 skipped** with private data and **3,142/1,312 skipped**
without, both **100% line/branch coverage**. Release: **1,040/1,040**, passed and
complete. These software checks do not close the native gaps above.

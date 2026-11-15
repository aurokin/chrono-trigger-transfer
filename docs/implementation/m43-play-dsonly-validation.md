# M43 DSONLY-1: DS-only gameplay validation

**Incomplete overall; gear-return matrix complete.** November 15, 2026.
[Evidence JSON](../../data/m43_play_dsonly_validation.json) retains all three runners'
results. PLAY-DSONLY-3 tests base `6c822a2`, branch
`t3/in-game-gear-return-check`. No converter code changed. Current evidence is under
ignored `local-data/runtime-probe/audit-20261115/play-dsonly3/`; earlier directories
remain read-only evidence.

**Post-Sanctum export now succeeds.** Default DS → SNES conversion of
`play-dsonly2/crown-reload/frozen/crown-outside-final.sav` exits 0, superseding
PLAY-DSONLY-2's return-tuple refusal. `export.report.json` reports the Crown,
DS-only inventory, history, Arena and Sanctum/Vortex losses; `export.srm.saveconv.sidecar.json`
is retained. SNES boot matches all ten mapped regions. Crono's helmet slot is empty;
menu defense is 153 (78 stamina + 75 armor). The displayed attack is 162.
Equipping Aeon Helm raises defense to 186 (adding 33). The party flies to Truce
Canyon, defeats three imps, leaves and saves on world `1F1`: count 52 → 53,
EXP 172706 → 172715, gold 92656 → 92720. The frozen save
`snes-01/frozen/aeon-after-battle.srm` (`90d0a5e8…`) fresh-reloads with every
mapped region exact. An initial save-helper attempt did not save; freeze refused
it. Manual menu confirmation then produced the validated checkpoint.

**Restoration matrix.** All conversions use the default campaign/policy and
explicit `--sidecar-in export.srm.saveconv.sidecar.json`. Destinations are the
original DS file, earliest native DS template (`native-pre-fair.sav`), and earlier
frozen save of this lineage (`used-01/frozen/sanctum-village-saved.sav`). The
original file's other slots predate this SNES-origin run (count 99 versus 52), so
the brief's earlier-frozen-save alternative is used. Each return exits 0 and its
adapter inventory has exactly two Master's Crowns in the bag, the Aeon/Aeonian
Helm worn (`200A`), and all other 37 DS-only bag counts identical to before the
trip. The untouched-slot control returns the Crown as worn (`201B`), one in the
bag, defense 193. `return-matrix.json` retains commands/stats;
`bag-comparison.json` names every DS-only item and all five counts.
All three DS equipment menus show Aeonian Helm and defense 186; their helmet
bags show exactly two Crowns. Six-category bag screenshot sweeps retain all
38 DS-only counts before and after each return. The control menu shows the
Crown worn, defense 193 and bag count one; its whole output file is byte-identical
to the original DS input. Every DS gear boot differs only at the documented
eight load-zeroed character bytes (7,26,27,94,95,103,122,123); every other
region is exact. No gear-return defect was found.

**Earlier findings remain bounded.** PLAY-DSONLY-2 found fresh SNES-origin D5
Sanctum gates disabled while native same-counter first-cycle DS enters
`28E → 249`; a separate agent owns that converter gap. The used lineage enters
and saves in village `249`, equips the Crown and leaves, but no inherited quest
has been completed. Interior saves in `249`, Arena `29B` and Vortex `298` were
refused on the predecessor's corrected converter. The predecessor's historical
unsafe Vortex export/black screen remains documented in the JSON.
Fresh Arena training completed (HP1500 → 1605; Ambrosia), saved and reloaded;
its locals/tertiary/character residuals were not fully classified.

**Fresh Extras menus open.** From the fresh post-training save, title Extras
loads Theater, Art Gallery, Dojo (54% learned), Item Encyclopedia (5%, Ambrosia),
Treasure Atlas (Antiquity visible) and Music Box. In-game Bestiary shows 0%.
Screens are in `fresh-title/` and `fresh-extras/`; movie playback, audible music
and exhaustive registry checks were not performed. No new save was made.

Still required: used Sanctum quest/reward/save/reload, cleared SNES-origin Vortex
unlock and newly played interior/exit saves, proven consumers for
events `5B`, `CD`, `1F2`, and full same-counter native event/player classification.
Fresh Sanctum opening is assigned separately. Passing T0 does not establish these
unplayed behaviors. T0 exit 0: 4,706 passed/5 skipped with private data, 3,397 passed/1,314 skipped
without, both 100% coverage (`/tmp/play-dsonly3-t0.txt`). Validation and session
cleanup are in the JSON and scratch report.

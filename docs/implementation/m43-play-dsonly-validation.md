# M43 DSONLY-1: DS-only gameplay validation

**Incomplete.** November 15, 2026. [Evidence JSON](../../data/m43_play_dsonly_validation.json).
PLAY-DSONLY-2 base `d1e3a15`, branch `t3/play-ds-runtime-audit`; predecessor
base `8e33727`, evidence commit `9affe5b`. No conversion code changed.
Paths below use ignored `local-data/runtime-probe/audit-20261115/play-dsonly2/`;
predecessor evidence remains under `play-dsonly/`.

**Fresh-template Sanctum access fails; native same-counter control enters.**
The SNES-origin D5 party landed at 600 A.D. (115,28), but walking north met
mountain terrain, with no Lost Sanctum label. Its native exit record 74 is
`390d5b8e02001100` (disabled); both Prehistory records are disabled too.
Native D5 `m15-native-ds/s41/frozen/m15-d5-end-of-time-resaved.sav` has the same
600 A.D. record enabled (`B9` first byte). The same flight/landing/walk reaches
“Lost Sanctum”; A enters map `28E`, then `249`, where the first-visit dialogue
plays and the Reptites reject the party as monsters. Screens:
`fresh-01/screenshots/0023*`, `native-d5/screenshots/0006*` and `0007*`.
The native control is first-cycle: clear count and title unlock both zero.
Its event `1FB=0A`, versus converted `00`, is a candidate cause; the exact
unlock predicate is **not traced**. Gaspar gave ordinary late-game guidance;
the converted 600 A.D. exit remained disabled afterward. Later post-Gaspar
flight attempts were misnavigated and are not another matched-position control.
Reconversion at the current base produces bytes identical to the predecessor's
fresh output (`17537e2c…`), so this is not merely stale conversion evidence.

**The used-template party enters and saves in the Sanctum.** It travels from
the inherited Arena through the Epoch to 600 A.D., enters `28E → 249`, and
moves through the village without the native first-visit rejection scene.
At village save point (30,5), saving file 1 advances count 49→50:
`used-01/frozen/sanctum-village-saved.sav` (`306bb3a5…`). Fresh-process reload
matches events, locals, primary/secondary locations, roster, inventory, gold,
names and techs. Tertiary location and characters differ: full acceptance is
not claimed. Quest continuation and complete inherited-state coherence remain open.

**Location refusal works for three interior saves.** Current default exports
refuse the new village save (`249`, with `28E` return tuple), predecessor Arena
save (`29B`) and native M14 Nameless Cave save (`298`, with `271` return tuple),
all exit 2 with a clear leave-area/refresh-return-tuples message. This supersedes
the predecessor's successful unsafe Vortex export and observed SNES black screen.
The fresh ordinary-world checkpoint (`1F1`, actual position 76,73 despite its
`fresh-gate-blocked-world` filename) exports exit 0. Its fresh reload matches
all mapped regions except characters. **Leaving the Sanctum once is insufficient:** the ordinary-world save
`crown-reload/frozen/crown-outside-final.sav` (`72d2f57e…`, count52,
`1F1` at115,28) still refuses (exit2) because return tuples2/3 retain `28E`.
This fails the requested post-exit acceptance check and the message's suggested
remedy; whether refreshing through a shared field repairs it is untested.
Reports and commands are retained in scratch.

**Gear and training remain bounded evidence.** The used DS menu shows two
Master's Crowns; equipping one on Crono raises displayed defense 186→193.
`used-sanctum-reload/frozen/crown-equipped.sav` (`8118c94e…`, count 51) has
helmet `201B`, one remaining bag copy and defense 193; a fresh reload matches
inventory/equipment, with tertiary/character residuals. This prepares the gear
return test; no SNES re-equipping, battle or DS return load is claimed.
The fresh lineage waits 200 seconds, saves count 51, returns to the Arena and
gets “Your monster should be back from training any moment now.” The completion screen shows HP1500→1605 and obtained Ambrosia
(`fresh-world-reload/screenshots/0019*`); count52 freezes this in
`fresh-world-reload/frozen/training-returned.sav` (`ab6cc158…`). The used
Bestiary opens at 34%; fresh Extras remain unchecked.

**Residuals:** the fresh ordinary-world return differs from the original SNES
events only at `1F2` (`18→04`, unexplained). Earlier `5B`/`CD` changes reset;
native D5 End of Time also holds `CD=6`. These correlations do not prove the
consumers. JSON lists the same-counter native event differential; full event
and player classification remains incomplete. Still required: fresh Sanctum
quests/battles/rewards, Vortex reachability and saves, used quest continuation,
all three gear return destinations, fresh Extras and post-training reload qualification.

Validation and session cleanup are recorded in the JSON and scratch report.

T0 exit0: 4,678 passed/5 skipped with private data, 3,369 passed/1,314 skipped
without, both 100% coverage (`/tmp/play-dsonly2-t0.txt`). Leak scan exit0.
All eight continuation sessions stopped; status confirms each port free.

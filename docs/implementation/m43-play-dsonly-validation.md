# M43 DSONLY-1: DS-only gameplay validation

**Incomplete: inherited quest reward unproved; two Vortex export blockers.**
PLAY-DSONLY-4 tested `3cba439` on `t3/play-lost-sanctum-vortex`, November15–16,
2026. [JSON](../../data/m43_play_dsonly_validation.json) retains all runners.
Artifacts below are under ignored `local-data/runtime-probe/audit-20261115/play-dsonly4/`.
No converter edits.

**High — valid post-Vortex world save refused.** Leave cave297 through its return
portal and save on world1F2 (142,86): `vortex-inside-reload/frozen/vortex-outside.sav`,
count14, SHA256 `216edd4d44451d29315bdd88d51ac122249e5c8e71306aa577a38e6db28a3c3a`.
Default `ct-convert ds-to-snes` (explicit slots1, original Enhasa SNES template)
exits2: “DS 0x2129 is 128, not 0 or 1.” The save has1CF=0 and freshly reloads.
An unconverted M14 native cave298 → world1F6/save/reload control reproduces it
(`native-vortex-mode-control-values.json`). A world reload/shared Geno Dome
visit/exit/world resave sequence clears the mode; its causal step was not isolated.

**High — native clock cap breaks restoration binding.** Convert
`enhasa_finalbattle_s1` onto `fair_pre`, defeat Lavos, save clear data, then play
and save inside the Vortex. Canonical timer359999 becomes359940. Exporting with
`--sidecar-in vortex-d6-unlock.sav.saveconv.sidecar.json` exits2 because the timer
is below359999. Outside and shared-field resaves still fail. Exact commands,
hashes and stderr are in the JSON and `vortex-{inside-refused,outside-bound,after-shared-bound}.stdout.txt`.
M42's native ROM producer/getter caps at359940; this run supplies a game-written
boundary example. No independent maximum-time native control exists. The timer
mirror is separate. No original-bound Vortex return pass is claimed.

**Fresh Sanctum passed.** Current `srm_side_quests2_s1` → earliest DS conversion
enters both eras. The medieval first-visit monster refusal is normal. Five
prehistoric Millennia Wood encounters won; Reptites revealed; Dragon's Tear
awarded and equipped on Crono. Outside save50 freshly reloads and round-trips
DS → original SNES → earliest DS with all captured history masks, inventory,
names, party and confirmed character fields exact. That returned lineage wins
five medieval encounters; the elder awards a Megalixir (0→1), stage1→2→3.
Outside save51 repeats the exact return (`tear-roundtrip.json`, `twoquest-roundtrip.json`).
Raw DS world reload comparators remain false only at eight documented
load-zeroed character offsets.

**Vortex played from SNES origin.** With/without `--unlock-new-game-plus`, early
NG+ and late D6 pairs have identical slot payloads. Early NG+ shows a Vortex but
has no Epoch; entry there was not claimed. Late D6's tested gate is disabled.
Beating Lavos produces clearcount1,1FB0A→4F, Ending01 and the unlock notice;
Future gates enable. Eleven encounters across five random rooms lead to297.
Inside save13 reloads and, without the older binding, refuses specifically for
a DS-only area. Outside save14 exposes the blockers above. After the shared-field
sequence, a new diagnostic export/return preserves all captured history,
inventory, confirmed characters and clearcount. This does not validate the old binding.

**Inherited state: limited evidence.** Original used-template medieval elder,
bridge, blacksmith, normalcy, guardian and inn branches recognize completed work
or normal services. Native shop/bridge controls agree. Prehistoric giver and
elder also acknowledge completed work, without new offers. The inspected progress
span differs from the original native template only in a traced entrance latch.
Outside saves51/52 export/return exactly; final shared-event delta is solely the
classified1F2 animation phase. No new quest reward was obtained; whole-chain coherence and exhaustive
quest availability are unproved. A documented unfinished native quest is the next test.

**Residuals classified.** Both-ROM writers/consumers identify5B as shared
arrival/scene state and CD as a portal/arrival selector. Changed1F2 middle mask3C
is Robo's reforestation animation phase: nine matching phase blocks, Fiona's
Robo-placement flag, visible native Robo work and stationary phase0→3; native
save49 reloads with all ten regions exact. Other bits remain separately scoped.
Independent D5/D6 event/player sweeps classify unchanged source-route variance,
battle/recovery/growth/gear variance, arrival cleanup, Epoch departure and savekind
(`native-differential.json`, `vortex-native-differential.json`). No blanket T1 equality.
Prior gear-return matrix and Extras menu checks remain passed; full quests,
terminal Vortex battles, movie/audio playback and exhaustive registries were not tested.
T0 and final cleanup results are recorded in the JSON.

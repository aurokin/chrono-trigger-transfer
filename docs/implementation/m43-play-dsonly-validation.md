# M43 DSONLY-1: Arena evidence and unsafe Vortex export

November 15, 2026 · **Partial; DSONLY-1 remains open.** Released behavior at
`8e33727aaea6939a7a8f6455a621fe34f6e33090`, branch `t3/play-ds-only`.
[Machine-readable record](../../data/m43_play_dsonly_validation.json).
All paths below are beneath ignored
`local-data/runtime-probe/audit-20261115/play-dsonly/` in the main checkout.
No converter code changed.

**High severity: an unrepresentable Vortex location exports successfully.**
The native M14 `chamber-native/frozen/nameless-cave-saved.sav` holds map `0x298`
(Nameless Cave, X29/Y20). Default `ds-to-snes`, slot 1, onto
`srm_side_quests2_s1` exits 0 (`old-vortex-export.report.json`). Selecting its
converted SNES slot leaves a black screen through frame 928; runtime identity
fails, and the map reads zero. This is an observed failed load, not a successful
identity check followed by a gameplay failure. The same native DS source visibly
loads its cave (`vortex-ds-native`); the original SNES template passes all ten
identity regions with identical slot-selection inputs (`snes-native-control`).
Reproduction, hashes and screenshots are in the JSON. The converter should refuse
DS-only source locations. The newly game-written Arena checkpoint below also has
an active DS-only map (`29B`) and exports without a location warning.

**SNES-origin Arena works on both templates through the recorded checkpoint.**
D5 `srm_side_quests2_s1` converted onto earliest `fair_pre:ds-raw` (`fresh.sav`)
and M14 `source-22851.sav` (`used.sav`, native `gamefaqs22851_s1`). The latter
has a Light Smidge in training, 38 DS-only bag entries and recorded Sanctum/Vortex
progress. Both forward reports have empty issues/losses and a general warning
that DS-only history remains template-owned; they do not individually disclose
inherited monsters or quests. Initial slot identity matches except the eight
documented DS load-zeroed character bytes. The used file remembers file 3;
two failed boot attempts are retained, followed by manual slot-1 selection and
capture/compare in `used-manual`.

- Fresh: carried Epoch flight, landing, era travel and End of Time entry; native
  Arena introduction; acquired Flame Smidge (HP1500, Trust15), eight starter
  consumables, then spent Slops to train in Prehistory. In-game Arena save:
  `fresh/frozen/arena-trained.sav`, map `29B`, X30/Y15.
- Used: Arena displays inherited Light Smidge, “Gone for training,” HP1500,
  Trust15 and Slops, matching M14's recorded stats. In-game Arena save:
  `used-manual/frozen/arena-inherited.sav`.
- Both saves fresh-load with events, primary/secondary locations, roster,
  inventory, gold, names and techs exact. Locals, tertiary location and characters
  differ; full reload acceptance is **not** claimed. Residual locals/tertiary
  differences remain unclassified.

Both checkpoint exports exit 0. Reverse reports list 7/38 item losses and 15/50
sidecar captures respectively; history appears in captures, absent from losses.
Four **offline** returns (each checkpoint onto itself and onto the earliest DS
file) restore captured Arena/area progress and DS-only bag counts exactly. These
have no intervening SNES play and were not loaded on DS. Return event differences
versus the original SNES source are recorded: Epoch parking and save-point latch
are classified; `5B`, `CD`, and fresh `1F2` remain UNEXPLAINED.

**Still needed:** both Sanctum entrances, quests/battles/items/gear and interior
saves; first-cycle/cleared SNES-origin Vortex access; used Sanctum coherence and
bag UI; Extras; training completion; SNES play/re-equipping and runtime return
matrices reproducing gear loss/duplication; native same-counter DS differential.
The attempted fresh Sanctum approach reached only its vicinity by air; no access
defect is claimed. All owned emulator processes were stopped and their ports
confirmed free. Exact resume steps are in the scratch `stop-note.md`.

T0 passed (exit 0): 4,631 tests with private data; 3,322 without; both 100% coverage.
Log: `/tmp/play-dsonly-t0.txt`. No conversion-code change; release check not rerun.

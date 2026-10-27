# Steam native converted-output validation

October 27, 2026. **Six of M39A's fifteen admitted plans passed scoped native
play/save/fresh-reload checks; broader M38/M39 remain open.** The
[JSON evidence](../../data/steam_native_conversions.json) records input/output
hashes, menus, saves, every byte difference, raw comparisons and cleanup.
Private evidence: `local-data/runtime-probe/pending-20261025/steam-nat/` in the
main checkout; herb mirror at `~/workspace/ct-m37/nat-20261027/`.

**M39A outputs:** DS → Steam at `03`, `08`, `15`, `1C`; Steam → DS at `15`,
`1C`. Chapter/counter, location, party/resources, equipment and inventory were
checked through native menus, DS captures and game-written saves. Consumers:
Marle's collision/apology (`03 → 06`); joined Marle's appearance during the
mother interaction; the already-open Cathedral passage (`81 → 82`); and
Leene's rescue thanks/Lucca's Princess Nadia reminder. First-cycle scope and
all existing gates stay unchanged. Four forward and two reverse outputs are
six distinct admitted plans, not all fifteen.

**M38E E1:** all three archived DS returns (`post_organ`, `tata5D`, `mel6C`)
load with the played party, gear, items and **419 / 4,474 / 11,182 G**, save
and fresh-load. Counts advance **6 → 7, 29 → 30, 34 → 35**. Every original
16-byte name record survives exactly; no history bits are lost. Their native
slot differences are checksum, save count and elapsed time only.

**E2 and new returns:** the archived Steam return from M38D's DS play loads
manual slot 2, saves and fresh-loads with 419 G; time advances **3,767 → 3,853
seconds**. Two newly played Cathedral conversions return through the capture/
played-return API and load on their origin platforms: 419 G on DS, 515 G on
Steam. These two additional return loads were not resaved. A separate M38B-derived
stress control (`Crown` primary, `Crono` repeated) is exported, saved on DS,
API-returned, saved and fresh-loaded on Steam; both names remain distinct.
It derives from earlier bounded name/gear edits, not the natural corpus. The
stale-stat predecessor correctly refuses; its native gear-recomputed control
admits. Distinct repeated Marle names and dialogue field selection remain open.

**Differences:** no unexplained mapped player repair was found. All thirteen
raw DS load comparisons retain exit **2**: exactly the eight documented opaque
character-byte clears, with all other captured regions exact. This is not an
all-byte pass. Native locals/event/loader rewrites remain explicitly unknown.
Four file-global DS changes at `7828/7829/7998/799C` match the documented
[native settings pattern](../research/ds-only-state.md); unselected adventure
slots stay exact. Installation changes only the selected Steam file; native
meta/common and auxiliary save writes are recorded separately. The exploratory DS opening
and two unchanged-manual-slot save attempts are excluded; all attempts remain.

**Cleanup:** all 27 prefix-user files, sizes, modes, types and symlinks restore
exactly; both archives hash `5378581e…ef7ff2f`. Test saves/userdata are retained
outside the game folder and copied locally. Game/input daemon and all thirteen
owned DS sessions are stopped; UDP 55960 is free. Original Steam PID 98468 is
unchanged, OFFLINE, Cloud ON. Online sync and haste were not inspected.

T0 exits **0**: ruff, basedpyright, xenon; private pytest **4,305 passed, 5
skipped**, absent-private **2,998 passed, 1,312 skipped**, both **100% line/branch
coverage**. No conversion-code change; release check not rerun. Remaining nine
plans, later/exclusive consumers, **V1/V2 vehicles and N1/N2 NG+**, unknown
global/history semantics and the name limitations above remain unverified.

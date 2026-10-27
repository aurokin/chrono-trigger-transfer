# Steam archive native checks — STEAM-ARCH

October 27, 2026. **Partial qualification; no gates widened.** The
[derived record](../../data/steam_archive_native.json) identifies inputs, diagnostic
overrides, native checkpoints, refusals and remaining questions. All 44 archive
hashes match M38E. These are archive-sourced controls, separate from the natural
Steam corpus; no corpus entries or converter code changed.

**NG+ admission remains unsafe.** A private X01 Steam→DS diagnostic preserves
events `1CF=10`, `1FB=45`, but DS retains the early template's extended latch
`0` and ending count `0`, rather than source latch `1` and Steam counts `(2,2)`.
Native DS world save/fresh reload retains that loss. Returning this save to an
X01 Steam template retains the template's latch/counts; successful native loading
does not establish faithful cycle transport. A separate native Steam NG+ start
from completed `29_dreamsend` produces counter `03`, events `10/45`, latch `1`,
counts `(1,1)`, Crono level 61 and 400 gold, then saves/fresh-reloads. No second
ending, independent counter increment, or complete converted-cycle consumer passed.

**Vehicles have bounded D5 passes.** Native `28_thefatedhour` boards the winged
Epoch, flies, changes era, lands in 600 AD and saves/fresh-reloads. Native End of
Time docking also saves/fresh-reloads. The thirteen serialized fields are recorded:
landed state/previous/selector `0/0/0`, Epoch `(400,272)`, flags `A0`, dock `1F1`;
End of Time `2/2/2`, same coordinates/flags, dock `1D9`. Steam→DS on an early
template boards/flies/lands, saves and fresh-reloads; its played DS return to Steam
also flies/changes era/lands, saves and fresh-reloads. This is a chained round trip,
not independent natural DS D5 history or T1. Grant/pre-wings, Dactyl and transition
states remain unqualified; live docking reached Epoch flags `F3`, outside admission.

**Late admission remains incomplete.** Searching 126 native DS saves finds exact
B4/map `188` locals. DS→Steam loads, saves and fresh-reloads. Steam→DS loads and
reaches field/battle control, but Save is disabled at primary `(34,27)`; the original
DS control enables Save there. The original DS extended byte 0 is `80`, while the
Steam source and converted DS value are `00`; the location mode also differs.
This is a save-state qualification gap, not a proven single-byte fix. Both native
and converted DS controls clear local `1FE` and refresh stale tertiary coordinates
`(21,52)` to primary `(34,27)`; those loader changes are not converter defects.
Matched C3/C6/CF/D4/D6 templates still refuse in both directions because locals
differ (2/1/8/2/4 bytes). D5 DS Gaspar advice and native Steam Lucca solar-energy
dialogue were consumed, but late Steam flag setters, Blackbird, Death Peak and D6
continuation were not qualified. The D2 world control saves; North Cape was not reached.

**Arena remains unqualified.** The public D6 training fixture has 577 seconds
remaining; late/cycle/locals, Arena consumables and dummy key items prevent an
admitted export. Its automated boot selected slot 3, caught by identity checks;
that load is excluded. Native D3 acquires a Flame Smidge (1500 HP, trust 15,
zero wins) and dispatches training, but the NPC forbids keeping records after
entry from outside EOT: the subsequent ordinary save retains zero Arena state.
No training sidecar reaches native Steam/return qualification. The Blackbird
`0E=80` control now refuses locals rather than misclassifying confiscation as Arena.
Navigation also reports Arena `29B` as `9B` through its nine-bit map mask.

All diagnostic exceptions are process-local mocks of counter/cycle/port guards;
locals, vehicle bounds, player coherence and write ownership remain enforced.
DS loader comparisons also retain eight known opaque character clears; the played
D5 End of Time reload additionally clears locals `20/1FE` and refreshes a tertiary
coordinate. These controls do not qualify arbitrary field histories.

T0: ruff, types, complexity and both suites exit 0: **4,422/5 skipped** with private
data and **3,115/1,312 skipped** without it, both **100% line/branch coverage**.
Release: **1,040/1,040**, passed/complete. Runtime evidence and test saves are retained
under ignored `pending-20261025/steam-arch/`, including a verified local copy of herb
evidence. All twelve owned DS sessions and the game/input daemon are stopped.
The complete herb prefix is restored hash-exactly (`5378581e…ef7ff2f`); original
Steam PID 98468 remains alive, OFFLINE, Cloud ON. Cleanup proof is in the JSON.

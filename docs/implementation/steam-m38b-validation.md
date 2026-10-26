# Steam M38B — resource semantics and bounded native controls

October 26, 2026. **Selected experimental cases pass; M38 remains open.**
[JSON evidence](../../data/steam_m38b_validation.json) contains hashes, controls,
confidence, limits and the proposed M39 corpus. Private artifacts are retained in
`local-data/runtime-probe/pending-20261025/steam-m38b/` in the main checkout and
`~/workspace/ct-m37/m38b-20261026/` on herb. Steam stayed offline, Cloud ON.

Gold at `R+11` and elapsed seconds at `R+15` are **u24le**, where `R` ends the
names (`0xB0F` normally). Native purchases/sale showed 600 → 300 → 100 → 200 G;
the saved 200 matches. A disclosed raw resource intervention displayed 65,540 G;
a native 300 G purchase crossed the 16-bit boundary to 65,240, saved and fresh-loaded.
Timer 3,590 seconds displayed 00h59 and advanced to 01h00. Setting the following
bytes independently to 1 and 2 changed neither displayed value; native saves
preserved them. The new writer then set gold 65,540 and time 65,530, preserving
those bytes. Native save stored 65,552 seconds (third-byte carry); fresh reload
showed 65,540 G and 18h12. These controls establish resource fields, **not the
opaque bytes' meaning or an NG+ coupling**. Two stationary consecutive slot saves
differ only in timer; save count remains unknown, not inferred to be absent.

The adapter now emits gold and timer seconds with confirmed field confidence and
reports the upper bytes as unknown native state. The experimental writer owns
exactly three bytes per resource, at dynamic offsets; four-byte writes fail.
Generated public tests cover dynamic names, independent upper bytes, storage
bounds and exact preservation. Steam remains outside CLI/browser/release scenarios.

All these additional writer cases loaded, displayed, saved and fresh-loaded:

- Main Crono name `Crono` → `Crown`, retaining five UTF-8 bytes. Repeated name
  remains `Crono`; dialogue/Unicode/Epoch consumers were not tested.
- Bag Padded Vest quantity 1 → 3; insert Bronze Helm ×1 into an empty helmet
  record, using the ID established by native purchase/sale. Other categories,
  portable item mapping and empty-record deletion remain unverified.
- Equipped Padded Vest and effective Magic 5 → 6. **Gear ID alone leaves stale
  Defense 16** through save/reload. Native equipping Bronze Helm recomputes Defense
  to 26 and Magic to base 5. A future planner must maintain gear/base/effective-stat
  coherence; load acceptance alone does not establish a correct equipment conversion.
- Cyclone learned count/mask and next-tech countdown 90 display and persist.
  A `total_tp=5` write persists, but no displayed/earned total-TP control or battle
  consumption proves that provisional field's semantics.
- At End of Time, native party swap gives Crono/Robo/Lucca with Marle reserve;
  three writer roster changes give Crono/Lucca/Marle with Robo reserve. This uses
  an explicitly labelled community archive, then a native save; it is not paired
  T1 or evidence of natural progression. General roster/joined-mask semantics stay
  provisional. The native control saved UI slot 1; the writer case explicitly
  saved UI slot 2 and preserved slot 1.

Installing each writer output changed only `save_01.bin`; meta/common and all
other files were exact. Native saves rewrote meta/common; their semantics and
common framing remain unknown. All test files/userdata were moved to evidence and
copied locally. The restored prefix matches all 27 pre-test files, types, modes
and symlinks (the backup archives also hash identically); only the original
`steam_autocloud.vdf` remains in the save folder. Game/input daemon stopped;
Steam PID 98468 unchanged, offline and Cloud ON in final UI. Actual online sync
and haste were not inspected.

T0 exits 0: ruff, basedpyright, xenon; private pytest **4,226 passed, 5 skipped**,
absent-private **2,919 passed, 1,312 skipped**, both **100% line/branch coverage**.
Release check **1,040 passed**, zero failed/unavailable, `passed`/`complete` true.
M38 still needs story state, SNES/DS item mapping and DS-only sidecars; resource
upper-byte/NG+ meaning, general field semantics and cross-platform planners remain
open. M39 should earn natural paired native checkpoints at opening, End of Time,
`5D`, `6C`, `88`, `BD`, `D6` and NG+, covering world/save-point/era transitions.
Freeze provenance and matched inputs, save/fresh-load both platforms, then classify
all T1 residuals before promoting transport. Keep edited/community saves as stress
controls; the archived End of Time total-TP candidate is 9,999,999.

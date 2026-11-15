# M43 LONG-DS continuous play: first stretch

November 15, 2026. **Incomplete; no full-route pass.** Question `LONG-DS` in
[playthroughs](../../plans/playthroughs.md). Conversion and harness revision:
`8e33727aaea6939a7a8f6455a621fe34f6e33090`; branch `t3/audit-long-ds-playthrough`.

Native SNES `mel6C` was converted once onto the earliest native DS `fair_pre`
slot 1 with default campaign/profile/policy and automatic sidecar handling.
Forward and initial return conversions exited 0 with empty loss lists. The
initial returned story record equals the source; two file bytes differ.
All reports and sidecars remain under ignored
`local-data/runtime-probe/audit-20261115/play-long-ds/` in the main checkout.
No conversion code changed.

The JIT-disabled melonDS DS session uses UDP 56010. The initial load's strict
identity check exits 2 solely on the eight documented character clears
(7, 26, 27, 94, 95, 103, 122, 123); all other mapped regions match exactly.
The native M15 input replay reached the End of Time but did not stay aligned;
live controller navigation resumed. The Mystic Mountains pillar prompt was
observed at approximately (12.5,12.44). Both scripted Reptite battles
finished and Ayla's rescue movie played. Ordinary descent battles required
healing. A generic A-button fight helper was stopped at an Item cursor; use
menu-aware inputs on resumption. Operator inputs also caused one mistargeted
Mid-Potion and a Marle KO/revival. These are player variance, not converter
findings. Two accidental naming-screen letters were deleted before Ayla was
accepted with her default name.

The apparent blank Crono / spaced Lucca names are inherited from the native
SNES source: offline decoding confirms all seven converted names equal it.
A native runtime name control was not run. The independent native DS `mel6C`
has normal full-width names and different existing stats/inventory/history.
Raw baseline differences are retained privately with unknown fields explicitly
marked `UNEXPLAINED`; they do not establish a gameplay defect.

The `6F` world save froze at count 35 (SHA-256 `55ca84fe…`), primary
(50,90). The native target is (49,89); a failed automatic save attempt moved
the party. Manual saving succeeded. Fresh reload matches all mapped regions
except the same eight character clears. Return conversion exits 0 with no
reported losses and matches played events, all locations, roster, joined mask
and keys; 104 selected-slot bytes differ from the initial 6C return. Native 6F
has eight event differences, all unchanged pairs already present at 6C: five
route/fair player-variance bytes and **UNEXPLAINED 011,013,A4**. Roster, joined
mask, keys and secondary/tertiary locations match. The 83 canonical player-field
differences are classified as independent player history, gear, naming and play
variance; the full field/value diff is retained privately. This is not a full
differential pass while those three event meanings remain unknown.

T0 exited 0: 4,631 passed/5 skipped with private data; 3,322 passed/1,314 skipped
without; both 100% coverage, lint/types/complexity pass. No release-check run
was needed because conversion code is unchanged. Sessions s01/s02 are stopped
and UDP 56010 is free.

Checkpoint results, checks, limits and resume evidence are recorded in
[data/playthrough_results.json](../../data/playthrough_results.json) and the
private `progress.json`, `stop-note.md`, and `report.md`. Later counters,
final Lavos victory, credits, New Game+ and the requested DS extras remain
unverified in this stretch.

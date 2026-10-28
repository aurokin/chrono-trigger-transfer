# Installed Steam CLI defect rechecks — STEAM-E2E-FIX

October 28, 2026, on base `a4cd481`. **E2E-1–E2E-5 fixed; the requested bounded
Arena chain, unchanged-path SNES route and admitted completed-source NG+ pass.**
[Derived evidence](../../data/steam_e2e_fix.json) records commands, hashes, raw
comparison failures, source provenance and limits. Private artifacts remain in
`local-data/runtime-probe/pending-20261025/e2e-fix/` and herb
`~/workspace/ct-m37/e2efix-20261028/`. Fresh wheel SHA-256 `047c24e7…8328a30d0`
was installed in a new task venv; its three changed source files match this checkout.
Steam build 11890051 stayed OFFLINE, Cloud ON, original client PID98468 alive.

1. **E2E-1 (P1): Arena next-hop capture.** Shared-value reproduction now excludes
   known Arena consumable entries on both platforms, just as it excludes restored
   name representation. Capture and snapshot revalidation use the same projection;
   snapshots retain actual counts. Ordinary inventory/shared bytes, source-item,
   identity, digest, profile, cycle and lineage checks remain. No admission gate
   widened. Regression variants restore Arena items in both directions, change
   shared state, emit a next sidecar and validate another played hop.
2. **E2E-2 (P2): unrelated discovered sidecar.** Steam commands ignore a parsed
   discovered sidecar for a different platform pair, warn and record the reason.
   Explicit wrong-pair inputs still refuse. Auto/required and discovered/explicit
   regressions pass. The README/guide describe keeping each hop's sidecar at the
   original intermediate path, without promising three-platform loss restoration.
3. **E2E-3–5:** scope warning includes bounded CF and saved Arena; Resume refusal
   names `save_03.bin` and manual-slot alternatives. Both have CLI regressions.
   The guide distinguishes normal Cloud-OFF/client-exit precautions from the
   already-offline, Cloud-ON/client-running procedure used here. Online Cloud
   reconciliation remains unverified.

**Arena:** installed export → Steam world movement/save/fresh-process load →
installed played DS return and next sidecar → DS movement/save/fresh-process load
→ installed played final Steam export and next sidecar → native explicit Load
and field/menu identity. The returned DS monster record and all seven consumables
match the source; remaining training is frozen at **346 seconds**. Its DS native
save retains the monster/items and advances 27 seconds, leaving **319 seconds**.
Both DS raw comparisons return 2 solely for the established eight character-byte
clears at region offsets 7/26/27/94/95/103/122/123; every other compared region is
exact. These raw failures remain recorded. No fresh Arena UI entry or monster
battle was performed. The final Steam leg loads; another save/reload there was
not run.

**SNES → real DS → Steam:** the D3 source is converted at `snes-ds.sav`, retaining
its adjacent first-hop sidecar. The installed Steam hop uses that same path,
reports the sidecar ignored, and loads/saves natively at `D3/1F6`. No path workaround
or sidecar removal. An explicit first-hop sidecar still exits 2. This run does
not freshly reload that native Steam save.

**Completed title NG+:** the unchanged retained STEAM-VAL DS output derived from
native Steam `29_dreamsend.bin` has admitted `D6/1DA` locals. Stock installed
conversion passes without overrides; output equals the completed Steam template.
It offers title NG+, starts the selected file, accepts names, plays Mother's
opening, reaches a world save and freshly loads it: counter `03`, map `1F0`,
cycle `10/45`, ending count/generation 1, level61 Crono, HP999/MP99 and 400 G.
This is a derived-source check, not a newly compatible native DS completion
sample. The original native completed DS control still refuses locals13/15/255.
The existing template already offers NG+; no global unlock installer is claimed.

Four folder exports preserve all eleven unselected/companion files and keep their
sidecars outside. T0 passes: ruff/types/xenon, **4,631 passed/5 skipped** with
private data, **3,322/1,314** without, both **100% line/branch coverage**. Release
check: **1,040 pass, 0 fail/unavailable; passed and complete true**. These checks
establish their recorded comparisons; native behavior is the separate evidence above.

Cleanup matches all 76 prefix archive members (27 regular files, three symlinks,
paths/modes/contents) and the separately captured userdata state. Owned game/input
processes and both DS sessions stopped; port55960 free. Steam remained OFFLINE,
Cloud ON. Nothing pushed, tagged, published or deployed. Online Cloud, native
Windows/Deck, every story route, whole-Steam-RAM parity and complete three-platform
loss restoration remain unverified.

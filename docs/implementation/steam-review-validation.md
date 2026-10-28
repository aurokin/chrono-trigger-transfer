# Independent Steam review — M41-REVIEW

October 28, 2026. [Findings, reproductions and checks](../../data/steam_review.json).
Reviewed the Steam CLI, container/adapter, directions, planners, writers, exact and
played sidecars, tests, declared version and operator/gate documentation from
`1d3bdd7`. Private scripts/logs remain under main-checkout
`local-data/runtime-probe/pending-20261025/m41-review/`. No native game ran.

**Confirmed findings, fixed (P2 unless stated):**

- **R1 — Save-root writes:** single-file input allowed a fresh `.bin` and its
  sidecar beside `meta.bin`/`common.bin`, despite the outside-folder procedure.
  All output/report/sidecar paths now refuse any ancestor containing both files,
  including unrelated roots, nested destinations and symlink aliases. Existing
  input files were never overwritten in the reproduction. This is a conservative
  signature guard; it cannot identify every possible live folder.
- **R2 — Admission:** reverse conversion checked the overwritten DS output but
  skipped the original template's story, save-kind and vehicle boundaries. DS
  counter `22`, Arena map `29B`, an off-point field and vehicle state `1` all
  passed. Both directions now run the original-input gate; forward also refuses
  a Steam Arena template. Transported player values retain their source checks.
- **R3 — Names:** DS names containing LF/TAB/DEL, or seven ASCII letters with a
  matching target length, passed forward while reverse required printable names
  of at most six characters. Forward now uses that same admitted domain after
  width normalization. No native rejection or dialogue effect was tested.
- **R4 — Dry-run mismatch:** `--dry-run --out ...` ignored an existing prospective
  sidecar, although the real write refused it. Both now refuse, including `off`.
- **R5 — Documentation (P3):** the operator guide and declared-version entry
  still described late worlds, NG+ and Arena as closed. Updated current scope,
  linked later evidence, clarified template versus source checks and corrected
  obsolete CLI-exclusion comments. Historical gate records remain dated evidence.

**Validation:** 17 focused regressions added; focused suite 279 passed. T0 passes:
Ruff, basedpyright, Xenon; **4,623 passed / 5 skipped** with private data and
**3,314 passed / 1,314 skipped** without, both **100% line/branch coverage**.
Private test outputs were isolated in this review's scratch directory. The frozen
release check is passed/complete: **1,040 pass, zero failed/unavailable**; it excludes
Steam. A seeded 2,000-case mutation sweep had no uncaught exceptions.

Replayed 108 previously successful Steam pairs from gate/world/late records:
**107 reproduce the recorded output hash**, preserve unowned/other-slot bytes and
return the exact original slot through the sidecar. The remaining pair, archive
`29_dreamsend.bin` → `m15-d6-lavos-savepoint-native`, now correctly refuses its
ordinary D6 field template, whose scope is closed. This stricter target requirement
needs the lead's attention when choosing templates; no source gate was widened.

**Not verified:** fresh native load/play/save/reload of these fixes, Windows/Deck,
online Cloud, every template/local-state combination, complete Blackbird escape,
or cryptographic save identity. Preserved opaque loader state remains bounded by
prior native evidence; a general native-validity proof is not claimed. The review
found no confirmed cipher-material leak, input overwrite or unowned-byte corruption.
No push, tag, publication or deployment; milestone/handoff decisions remain with the lead.

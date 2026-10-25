# Handoff

Updated October 25, 2026. Task G implementation branch; lead review/merge remains.
This file is overwritten each session and stays under 80 lines.

## State

- 1.0.0 release candidate; default campaign profiles carry story and player state
  through D6. M1–M31 closed except M29 (cross-platform CI, user decision).
- Version-name guard implemented on `t3/implement-guard-brief`, in its own worktree.
  Never pushed, tagged, published, or changed master/main-checkout tracked files.
- Adapters expose unsupported SNES name bytes, invalid DS Shift_JIS and Japanese
  DS name text as `Version check:` warnings. CLI/browser include selected input
  role, slot and affected fields on stderr, JSON reports and browser summaries.
  Guard itself never refuses or changes writes; existing lossy campaign refusal
  rules remain. Direct direction API reports are unchanged; adapter IR contains
  diagnostics and `report_input_identity` is available for report integration.
- Supported-version wording added to README, operator guide, release notes and
  changelog. No reliable region byte was established; no warning proves nothing
  about region/hacks. Unsupported custom/edited USA names can also warn.
- Evidence: main checkout's ignored
  `local-data/runtime-probe/versions-20261025/guard/report.md`, comparisons, native
  session records, corpus sweep, CLI reproduction and check logs.
- Final T0: ruff, basedpyright, Xenon clean; pytest 3,777 pass/5 skip with private
  data and 2,669 pass/1,113 skip without, both 100% statement/branch coverage.
  Release check 1,040 pass, zero fail/unavailable, complete. Corpus 193/193
  recorded slots (51 pairs + 91 unpaired entries): zero version warnings.
- Owned emulator sessions stopped through harness; ports 55860–55862 free.

## Review / next

1. Lead reviews and integrates this branch and its ignored `guard/report.md`.
   Other agents own bag-order/sidecar work and EU research; neither was edited.
2. No new region has continuation validation. Native sample save checksums match
   the USA codec but names are wrong, so shape/checksum cannot identify a version.
   Japanese DS includes English defaults; Japanese names alone do not prove region.
3. EU agent's `local-data/runtime-probe/versions-20261025/eu/report.md` finds a shared
   USA/EU French name-codec gap (custom accents and a 12-byte default Chrono).
   This task warns on unsupported bytes; it does not implement that codec.
4. M29 and release/publishing remain the user's decision. Existing release and
   web-page operation records remain in docs/implementation/ and release notes.

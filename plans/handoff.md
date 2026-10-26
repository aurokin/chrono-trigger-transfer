# Handoff

Updated October 25, 2026. Overwrite at session end; keep under 80 lines.

## State

- **1.0.0 release candidate.** M1–M32, M34 and M35 closed; M29 (cross-platform
  CI, disabled GitHub workflow) remains open. Publishing is the user's call.
- **M33 Japanese DS qualified on this branch**, `t3/implement-m33-runtime-probe`,
  awaiting lead review/merge. No push/tag/publish/deploy or tracked main-checkout edit.
  Implementation `adbd4a3`; final commits/report in ignored
  `local-data/runtime-probe/versions-20261025/m33/report.md`.
- JP revision-0 YQUJ: 306 structured USA DS ROM spans mapped (156 exact, 149
  relocated, one five-position name limit); 710 event-save/648 field scripts match.
  Native English early/mid/late/NG+ have recorded USA ancestry; an independent
  Japanese opening carries custom kana and default kana/kanji/Epoch names.
- JP language is settings `+2C` and slot `2208`; only JP reloads the latter.
  Both remain template-owned. Valid Japanese DS names no longer warn. Names USA
  SNES cannot hold preserve its template spelling, report loss and return exactly
  with the sidecar. Played return restores all 128 name bytes, freshly read.
- Evidence: `docs/implementation/japanese-ds-validation.md`,
  `data/ds_japan_validation.json`, `data/ds_japan_span_mapping.json`, corpus and
  playthrough manifests. Native
  cross-loads, four paired T1 points, six converted T2 cases, both NG+ legs,
  Japanese dialogue/Arena save/fresh reload and played Japanese-name return pass.
- Final T0 logs under ignored `m33/precommit-evidence/`; 100% statement/branch
  coverage with and without private data. Frozen release check remains 1,040 pass,
  complete, no re-freeze. All owned sessions stopped and ports 55890–55899 free.
- Campaign profiles remain defaults: world/save-point saves through D6, NG+
  included; `*.default` retains template story; optional title unlock M30.
  M34 returns full SNES bag order; M32 supports USA/European English/French DS.
- Browser page remains live at <https://chrono-trigger-save-transport.vercel.app>,
  serving the build before M32/M34/M35/M33. This branch changes only factual
  supported-version strings. Redeploy still needs the owner's fresh Proton Pass
  session (`secrets-bootstrap`); see `docs/implementation/web-page.md`.
- Owner ROMs/saves, extracted code and all runtime sessions remain ignored under
  `local-data/`. Worktree tracked scaffolds restored; private payload child links
  stay ignored. No raw payload is staged or committed.

## Next

1. Lead: review/merge this branch and its report. Japanese SFC remains unverified.
2. Owner: refresh Pass, then decide browser redeploy and release.
3. Owner: re-enable CI for M29. More versions remain optional work.

## Known limits

- No independent full JP campaign replay; seeded samples declare USA ancestry.
  No wireless/hardware/other-revision/hack qualification.
- JP runtime checks used a private ROM-mapped globals helper; production harness
  and its USA-only automatic world-entry guard were not extended.
- Arena introduction/movement/save and ordinary Adventure reload were exercised;
  monster selection/training/battles/post-reload Arena consumers were not assessed.
- No native identical-input replay for M18 routes; Third Eye dodge rate unsampled.
  Stored derived stats the source menu would not reproduce remain carried as stored.
- Browser mobile, Safari app, screen readers and real drag/drop remain untested.
  Name clues cannot authenticate region, and renamed parties can evade the guard.

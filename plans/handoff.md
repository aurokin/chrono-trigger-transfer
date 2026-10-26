# Handoff

Updated October 25, 2026. Implementation branch `t3/implement-m36`; do not push
from this delegated worktree. Main checkout tracked files were not edited.

## State

- M36 implementation: explicit `--snes-version usa|japan`; omission assumes USA
  with a warning. Japanese SFC kana codec and Japanese DS name transfer via
  `--ds-version japan`. Unrepresentable names retain target spelling, report
  losses and return via sidecar; shared ASCII blanks/digits transfer normally.
- Code commits: `33f41a8` codec/version API; `67b0a9e` DS-origin restoration
  into different templates; `34960ae` unknown-target preservation and JIS wave
  glyph. Evidence and native residual regressions follow in the branch log.
- Static map: 155 USA spans (94 exact, 52 relocated equivalents, nine localized
  differences), 25 gameplay-table spans exact; standard equip restrictions match.
- Native JP early/mid/late/NG+ descendants and independent kana opening;
  `data/snes_japan_corpus.json` has five native sources and 13 version-declared
  pairs, kept separate because raw SNES bytes cannot identify their codec.
  All 13 native event residual sets are classified, including NG+ `060`/`1FB`.
- Final-code T2: 24/24 regional cases. Played SFC-origin names: all 48 bytes
  exact through USA/JP DS; DS-origin: all 128 bytes exact, including different
  DS templates. Converted Gina dialogue/200G, forest battle (+6 EXP/+2 TP),
  normal save and fresh reload pass with all captured regions and names exact.
- T0 exit0: 4051 private / 2793 public tests, both 100% statements/branches;
  release 1040 pass, zero fail/unavailable, passed and complete. Real exit codes:
  `local-data/runtime-probe/versions-20261025/m36/finish-checks-evidence/`.
  The frozen release baseline remains unchanged at 1040 cases.

## Handoff to lead

- M36 engine is closed in the milestone/evidence records. Final T0 and shutdown
  audit: `m36/finish-checks-evidence/` and `m36/finish-shutdown-audit.json`.
- Lead: review/cherry-pick this branch; no push/tag/publish/deploy was authorized.
- Design owner: wire browser version controls and inspection bridge. Python API
  accepts SelectedFile.version and inspect(..., snesVersion="japan"); worker
  inspect lambda currently forwards only bytes/filename. All inherited `web/`
  edits were reverted; page support wording remains USA SNES until those controls
  are wired. Private handoff: `m36/design-owner-note.md`; report: `m36/report.md`.

## Unchanged limits

- No independent full JP campaign replay, hardware, other revisions/hacks or
  exhaustive semantic comparison of localized code. M29 CI remains open.
- Browser mobile, Safari app, screen readers and drag-and-drop remain untested.
- Raw saves/ROMs/sessions stay ignored; runtime sessions are never deleted.

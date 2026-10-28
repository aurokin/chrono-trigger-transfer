# 1.1.0 release-candidate audit — RCA2

October 28, 2026. Reviewed base `29ba869` on `t3/review-runtime-probe-rca2` and
prepared the local 1.1.0 candidate. [Machine-readable evidence](../../data/rc_audit_1_1_0.json).
**No release blocker found within this audit's scope.** Publication remains the
owner's decision; M40's online Cloud and native Windows/Deck imports remain unverified.

## Findings and corrections

- **P3, fixed — stale scope/version descriptions.** Bumped package/lock metadata
  to 1.1.0, added a distinct `release_version` to declared identities (retaining
  schema `version: 1`), updated CLI help and browser-engine version defaults, and
  corrected README, operator guide, INDEX and project status. Added
  [release notes](../release-notes-1.1.0.md) and the 1.1.0 changelog. History confirms
  DeSmuME truncated-payload, Windows-test and browser-QA fixes preceded `v1.0.0`.
  Persistent experimental profile/report IDs remain for compatibility.
- **P3, designer follow-up — static browser labels remain 1.0.0.**
  `web/index.html:264`, `web/help.html:191` and `web/mock-engine.js:229` still declare
  1.0.0. The brief reserves those files to the designer; they were not edited.
  The generated manifest and engine report 1.1.0. Coordinate those label changes
  before deploying a 1.1.0 browser build; this does not block the CLI artifact.
- **P3, unresolved historical citation — Steam guide availability.** HEAD returns
  404 for guide `2482326379`; access/server refusals and DNS failures remain
  unverified. A private GitHub CI URL's unauthenticated 404 is not a failed run:
  read-only authenticated API confirms run `40270190399` succeeded at `f8c1db8`.
  That historical run does not qualify this candidate's platforms.

## Installed artifact and preservation audit

`uv build` builds the wheel from the sdist. A fresh external Python 3.13 venv
installs only that wheel; commands run outside the checkout with no source-path
injection. Metadata, `--version`, command help and both native-corpus SNES/DS
conversions pass. With the real pinned build-11890051 executable, both retained
native and archive Steam inputs pass dry-run, DS → Steam → DS and
Steam → DS → Steam. Returns restore the entire DS file and encrypted Steam file
exactly. Unknown executable exits 2, records the gate reason, and creates neither
save nor sidecar. Inputs remain hash-identical.

Independent installed-adapter checks confirm selected DS/SNES checksums and other
slots; Steam/DS ordinary writes stay inside explicit plan ranges (plus DS checksum),
and encrypted exports preserve container header/padding. These are offline byte
checks, not new native load/play evidence. Prior installed native acceptance and
its fixed Arena/two-hop findings are linked in the release notes.

The installed release checker uses manifests extracted from the sdist:
**1,040/1,040 SNES/DS cases**, 58 manifests, zero failures/unavailable;
`passed=true`, `complete=true`. Steam is outside that frozen catalog.
Wheel/sdist contain UTF-8 source, curated text/JSON and metadata only. Inventories,
checkout comparisons, binary/extension checks, account-path scans and known cipher
material scans find no raw saves, ROMs, executables, game-file/decoded-script dumps,
key material or account identifiers. Steam tables are derived mappings; cipher
P/S/seed/mask material comes only from the supplied executable in memory.
The final sdist hash/inventory live in private scratch to avoid an archive self-hash.

## Checks and limits

T0 exits 0: Ruff, basedpyright (0 errors/warnings), Xenon; pytest **4,631 passed /
5 skipped** with private data and **3,322 / 1,314** without, both **100% statement
and branch coverage**. Local Markdown paths, headings and reference links pass
across README, docs and plans, excluding archive sources. External checks are
HEAD-only status checks; refusals/network failures are not passes.

Scratch scripts, commands, logs, output hashes and artifact inventories remain at
`local-data/runtime-probe/pending-20261025/rca2/` in the main checkout. The lead
owns handoff/milestone updates. No fresh gameplay/emulator session, browser runtime,
live deployment, online Cloud reconciliation or native Windows/Deck import was
verified here. No push, tag, publication or deployment.

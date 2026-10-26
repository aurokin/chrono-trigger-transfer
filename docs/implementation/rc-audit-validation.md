# 1.0.0 release-candidate audit

October 26, 2026. Reviewed `dfd9994` on `t3/review-rc-audit`; documentation-only
changes. [Machine-readable evidence](../../data/rc_audit.json). No release blocker
was found within this audit's scope. Publishing remains the user's decision.

## Findings and corrections

- **Low — stale release descriptions.** Corrected Japanese SFC support, completed
  browser version controls, emulated-mobile QA and M1–M36 closure. Steam's M38A
  reader/writer is experimental, unsupported and unavailable through CLI/browser
  conversion; native acceptance is unverified. Retained the incomplete M18 native
  replay qualification and distinguished historical CI from later commits.
- **Low — stale M29 readiness status.** Added a dated follow-up; the earlier JSON
  snapshot remains intact. Read-only authenticated GitHub API checks confirm run
  `40270190399` on `f8c1db8`: quality and Ubuntu/macOS/Windows jobs all succeeded.
- **Low — refusal-report availability.** Installed DS → SNES with the `fair_pre`
  DS source and M36 `kana-opening.srm`, slot 1, `--snes-version usa`, exits 2,
  suggests Japan and creates neither output nor report. Its dry run emits an
  error report; changing to Japan succeeds. Documented the existing diagnostic
  behavior. Inputs remain unchanged; corrected output has a valid checksum.
- **Low — external citation availability.** A historical Steam guide returns
  HEAD 404 / GET 429. No replacement was established. Other access/server refusals
  and Pyodide DNS failures remain unverified; they are recorded, not called passes.

## Package and verification

`uv build` produced a wheel from the sdist. A fresh external Python 3.13.13 venv
installed only that wheel; commands ran outside the checkout with no source-path
injection. Version/help, both native-corpus directions, refusal/dry-run/correction
and import guards pass. The three outputs retain both unselected slots exactly
and have valid selected checksums. The installed offline release check passes
**1,040/1,040 cases**, 58 manifests, zero failures/unavailable;
`passed=true`, `complete=true`. These checks reproduce bytes, not gameplay.

Wheel/sdist inventories contain only UTF-8 source, curated text/JSON and metadata;
no saves, ROMs, states, tool binaries, executables, `local-data/` or Steam key
material. Steam cipher source derives tables from a user executable, with no
bundled table constants. No production import references the experimental modules;
guarded installed conversions and browser imports never reach them. Package/CLI,
browser page/manifest and engine report **1.0.0**; MIT license, Python requirement,
entry point and declared game/emulator identities agree. Full inventories and the
final sdist hash are in ignored scratch, avoiding an archive self-hash.

T0 exits 0: Ruff, basedpyright, Xenon; private pytest **4,220 passed / 5 skipped**,
without private data **2,913 passed / 1,312 skipped**, both **100% statement/branch
coverage**. Local Markdown paths/headings pass; private evidence links resolve
against the main checkout. External results and exceptions are in the JSON.

The lead should refresh the milestone page's old date/future-version paragraph
and M35's “never refuses” wording, then link this audit from the handoff; neither
planning file was edited. Scratch scripts, logs, reports and artifacts remain at
`local-data/runtime-probe/pending-20261025/rc-audit/` in the main checkout.
No gameplay, browser runtime/deployment, Steam native acceptance or new
Windows/Linux run was verified here. No push, tag, publication or deployment.

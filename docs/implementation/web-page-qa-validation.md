# Browser QA beyond Chromium

Tested October 25, 2026 (October 26 UTC), against commit `f179d07` and the live
[Vercel page](https://chrono-trigger-save-transport.vercel.app). Findings only;
no engine or design changes, publication or deployment. The local build's manifest,
HTML, CSS, app and engine matched live assets exactly (wheel SHA-256 `b45af95b…6ba6b`).
Machine-readable results: [web_page_qa.json](../../data/web_page_qa.json).

## Established

- **89 cases / 24 suites passed**, with **68 independent CLI byte comparisons**.
  Firefox and WebKit each passed six flows (forward, reverse, sidecar return,
  DeSmuME source, title unlock, keep-story) plus Japanese-SFC source and destination
  nudge/refusal/one-click fix flows, locally and live.
- iPhone 15/WebKit and Pixel 7/Chromium profiles completed forward, reverse and
  destination-version refusal/fix/download locally and live. No horizontal overflow
  was measured. File/slot/version/button/download controls were tapped successfully;
  measured button/label/save-download targets were at least 24 CSS pixels per axis.
  Short inline links were measured separately; physical-device usability is unproven.
- DataTransfer file drops into both boxes passed in all three engines, locally and
  live, including wrong types and a same-platform file in the other box. Chromium
  also passed trusted CDP drag events. Recovery produced CLI-identical downloads.
- **389 settled axe scans, zero violations.** ARIA snapshots expose named file
  controls, slot/version radio groups, result regions and downloads. Mutation logs
  show runtime/package/ready and conversion-progress text; focus reaches the result
  heading and the fixed version radio. Keyboard refusal/fix/download passed locally
  and live in Firefox and WebKit (Option-Tab in WebKit). Native pickers were supplied
  by Playwright; spoken screen-reader output was not tested.
- All engines refused zero-byte and 8 MiB files, handled a blocked runtime CDN and
  recovered on reload. Local malformed manifests, wrong digests and altered wheel
  bytes refused safely in all engines. Pre-read files converted both ways offline
  with CLI parity. Observed page requests were GET only; no page errors occurred.
- T0: ruff, basedpyright and xenon exit 0; private pytest **4,191 passed, 5 skipped**;
  without private data **2,885 passed, 1,311 skipped**; both reached **100% coverage**.

## Findings, most severe first

1. **Medium — initialization diagnostics lose their cause in Firefox/WebKit.**
   Corrupt the local manifest or wheel, then expand Technical detail: only stack
   frames appear. `SaveEngine.load()` retains the specific invalid-manifest or
   integrity error in `Error.message`, but `web/app.js` displays `error.stack`
   preferentially; these engines' stacks omit the message. Generic visible advice
   blames connectivity. Include the message with the stack. Safe refusal and reload
   recovery passed; conversion correctness was unaffected.
2. **Low — the live announcer remains “Converting…” after refusal and success.**
   `#announcer` retains progress text after either result. The correct result heading
   receives focus, so outcome information is available through focus; there is no
   completed live-region message. Update or clear progress after `showResult`.
3. **Low — brief button contrast dips during the 150 ms color transition.** Five
   immediate scans measured `#convert-label` at **2.87–2.98:1**. All four desktop
   suites passed after a 250 ms settle. Avoid transitioning foreground/background
   through the low-contrast midpoint. Original and settled observations are retained.

## Evidence and limits

Private evidence is under
`local-data/runtime-probe/pending-20261025/qa-web/` in the main checkout: `report.md`,
`cli-baselines.json`, `build-live-audit.json`, `checks.json`, `tools/`, `results/`
(JSON plus ARIA YAML), `shots/`, and ignored `fixtures/` (inputs/downloads).
The JSON record identifies exact suites, reproductions, hashes and evidence paths.
Initial harness failures are retained and classified separately from product findings.

WebKit offline emulation makes even a standalone browser-created
`File.arrayBuffer()` reject `NotReadableError`; going online restores reads. This
isolates the failure from app code, but does not establish actual Safari behavior
when disconnected. Already-read bytes still convert/download offline. No physical
mobile device, Safari app, VoiceOver/audio, Finder drag, native picker interaction,
gameplay, memory/performance profiling or new release check was performed.

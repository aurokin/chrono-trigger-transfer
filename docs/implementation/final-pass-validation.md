# M47 final pass: actions and preview reports

The shared result sentences now describe game choices without command-line flags.
An enumerated action list carries version, slot, restoration, title-unlock and
preview choices; the CLI renders flag hints from it. The browser exposes player
fields and keeps raw diagnostics in the downloadable report. Inspection admission
and name explanations use player wording too. The [API reference](web-page.md)
includes refreshed real JSON and the complete action/control mapping.

`ct-convert SOURCE DESTINATION --preview --report PATH` writes only the requested
report, with status `preview` or `refused`, on SNES/DS and Steam. Inputs and save /
restoration outputs remain untouched. The existing path protections still apply.
The immediate Steam return prints “Nothing needed to change: the destination slot
already matches the source.” A zero-value restoration says “Restoration file
checked; no values needed restoring.” Focused tests cover the exact return bytes,
preview/refusal report writes, and neutral templates / structured action hints.

The [machine-readable evidence](../../data/final_pass_validation.json) records the
built-engine replay. All 28 cases pass, including 13 conversions with save and
restoration bytes identical to independent CLI runs, two previews, and twelve
refusal kinds. All observed HTTP requests are GET; no console/page errors occur.
Player fields were scanned for flag syntax and internal policy terms. The private
replay scripts were copied from `api-doc/` to ignored
`local-data/runtime-probe/audit-20261115/final-pass/` in the main checkout. Replay
uses the commands in [the original validation](browser-engine-api-validation.md),
substituting that scratch directory. No original scripts or design files changed.

Release qualification remains 944/944 with `passed=true` and `complete=true`;
no planners or frozen cases changed. T0 acceptance is recorded in the JSON.
Firefox, Safari, mobile devices, screen readers, gameplay, offline cold startup
and deployment were not verified. No emulator sessions were started.

# Post-M28 cleanup review

October 25, 2026. Reviewed `8f93296..f179d07` before editing: title unlock,
version guards, regional name codecs, SNES bag restoration and the Python browser
engine. Steam and browser design files were excluded. [Record](../../data/cleanup3_validation.json).

## Findings

- Browser inspection accepted a valid DeSmuME footer without checking its inner
  DS payload. `web.inspect(DsDsvAdapter().wrap(b"x"), "invalid.dsv")` raised
  `IndexError` at the title-gate offset. Wrapped 8 KiB payloads also crashed.
  The loader now validates the normalized DS size/header first; inspection and
  conversion refuse truncated or malformed payloads through their existing error
  contracts. The regression uses synthetic inputs and checks that no output exists.
- The browser guide said source name clues always take precedence, although the
  destination guard correctly identifies an unreadable SNES destination. Updated
  the wording to match the existing regression and implementation.
- The DS format table still described the Epoch record as ten text bytes; it now
  states the full native 16-byte field already documented for character names.
- A key-loss comment named the retired story-crossing planner. It now identifies
  the active campaign consumer. No confirmed conversion-byte defect was found.

## Simplification and checks

Browser inspection shares one parsed save among slots. On the checked synthetic
input, SNES parse calls fell from six to one and DS calls from five to two, with
identical inspection results. Omitted-version reporting reuses its first identity
decode while retaining name-clue/assumption order. A single-use reverse-name
fallback helper was inlined. A loss-summary test now uses independent expected
messages instead of calling the same implementation to build its expectation.

Both T0 data configurations pass at 100% statement and branch coverage; lint,
types and complexity pass. The before/after release reports are identical:
1,040 pass, zero failed/unavailable, `passed=true`, `complete=true`. The local
Markdown path/fragment check covers README, docs and plans, excluding archive
source documents, with no broken links. Counts and commands are in the record.

Legacy ordinary-only bag restoration, per-platform name limits, title proof and
write validation, and meaningful codec/round-trip tests were retained: their
different policies protect established behavior. No profile or public field was
removed. No emulator, browser runtime, external HTTP links, Windows or deployment
was verified. Scratch reproductions, logs and reports remain under ignored
`local-data/runtime-probe/pending-20261025/cleanup3/` in the main checkout.

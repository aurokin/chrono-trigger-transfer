# M47: command and summary consolidation

Work in progress, November 15, 2026. Machine record:
[data/m47_shape_validation.json](../../data/m47_shape_validation.json).

The first implementation stage moves the player wording and summary builders into
`saveconv.player_summary`. SNES/DS CLI conversions build their summary after recording
restoration-file use and output captures. The CLI prints its `text`, the JSON report
contains it as `playerSummary`, and the browser consumes that payload. Browser version
signals remain additional inspection metadata. The existing parity test compares the
report and browser text and restoration contents in both directions, with and without
keeping the destination story. The damaged-bag explanation is no longer prefixed twice;
its underlying inventory diagnostics remain available.

Conversion code and profiles are unchanged. The frozen release check passes all 944
cases, complete, with zero unavailable. The 212-entry corpus sweep is identical to the
post-retirement sweep: 209 entries convert, three malformed DS bags refuse, and no
converted entry has a return-trip story, player, bag-content or shared-settings mismatch.
These are byte and canonical-state checks; no gameplay was performed.

The public result envelope, single command, renamed flags and restoration files, Steam
fold-in, keep-story inventory change, player documentation rewrite, real-save command
transcripts and Pyodide verification are still pending. The page design files have not
been edited. The current command surface remains available during this intermediate
stage; this record does not claim M47 completion.

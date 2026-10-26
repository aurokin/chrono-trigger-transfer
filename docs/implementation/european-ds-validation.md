# European DS and French names (M32)

The owner-dumped revision-0 European DS ROM (YQUP) shares the USA save layout,
checksums, gameplay tables, event scripts and name renderer. All 300 cited DS
ROM spans match at the same addresses; 10,380 of 10,381 NitroFS files match.
Differences are build date, secure-area padding/relocated identical BIOS wrappers
and three wireless constants. No region option is needed. Exact identities and
results are in [the evidence](../../data/ds_europe_validation.json) and
[declared versions](../../data/declared_versions.json).

Native EU early (`03`), mid (`6C`), late (`D6`) and New Game+ saves were seeded
from recorded USA native ancestors, played, saved and freshly reloaded on the EU
ROM. This qualifies cross-loading and EU-written continuation, rather than an
independent European campaign replay. The EU-written early save also loads,
moves, saves and freshly reloads on USA. Paired EU samples retain the ancestors'
classified event residuals against USA SNES saves and pass bidirectional T1.
Six converted early/mid/late T2 cases and both New Game+ legs pass save/reload.

The New Game+ SNES load recomputes two rock-availability bytes (`0458/045B`,
`80→00`). ROM `C282E1..C28320` clears/rebuilds that five-byte availability area;
the converted loadout has no rock equipped. The original failed comparison is
retained. The qualified run admits only those exact differences, plus the
existing DS load-zeroed character bytes and field-load rewrite rules.

The [French codec record](../../data/ds_french_name_validation.json) maps all 47
keyboard codes `8502..8530` through `system.msg` and the font. English/French
name entry has six positions; serializer and confirmation copy a 16-byte record.
The old ten-byte read truncated French default “Chrono”. Native French keyboard,
save/reload and return-trip observations are recorded with hashes and screenshots.
SNES retains its five supported-glyph limit: an unrepresentable DS name keeps
the destination name, reports the loss and travels in the restoration file.

Converted EU Arena dialogue, monster selection and its native status/training UI
use the converted party state. The native Arena save advances the counter 24→25,
keeps the main End of Time location and freshly reloads under the existing field
rewrite rules. The French played return also visits Gina, receives
200G, saves and freshly reloads with all 128 name-record bytes exact. The JSON
records native save/reload boundaries, final T0 and release checks. Raw sessions,
inputs, screenshots and saves remain under ignored `local-data/runtime-probe/versions-20261025/m32/`.
Japanese DS is qualified separately by [M33](japanese-ds-validation.md). Japanese
Super Famicom, other revisions, ROM hacks, wireless interoperability and
cross-platform CI (M29) remain unverified.

Japanese SFC was qualified later by [M36](japanese-sfc-validation.md), with an
explicit SNES codec choice; the earlier SFC limitation above is historical.

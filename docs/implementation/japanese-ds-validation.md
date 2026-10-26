# Japanese DS and Japanese names (M33)

The owner-dumped revision-0 Japanese DS ROM (YQUJ) uses the supported container,
checksums and gameplay IDs. The [span audit](../../data/ds_japan_span_mapping.json)
maps all 306 structured USA DS evidence spans: 156 exact, 149 relocated equivalents,
one different native name-entry limit. All 710 `eve_save` and 648 field scripts
match; 10,269/10,381 named NitroFS files match. Localized messages/fonts, graphics,
movies and build metadata differ. ARM7 and overlay 8 match completely. This is a
bounded span/script comparison, not exhaustive semantic equivalence of every
changed instruction. [Evidence and hashes](../../data/ds_japan_validation.json).

Both serializers write language to settings `+0x2C` and adventure slot `0x2208`.
The JP loader additionally restores the slot word; USA/EU do not. Values are `0`
Japanese, `1` English (`3` French on USA/EU). Native Japanese saves reload in
Japanese with English firmware. The in-game switch resets only unshown names via
`D5A/D5B`; named Latin records render in Japanese mode. Existing SNES→DS writes use ASCII
Shift_JIS Latin, which the JP renderer accepts; native full-width defaults also
load unchanged. Conversion leaves language
template-owned. No region flag or new byte ownership is needed.

JP entry has five positions; name serialization still copies the full 16-byte
record. A native new game produced custom `あいうえお` and `ルッカあ`, default
kana, `魔王`, and Epoch `シルバード`. USA SNES keeps its own name where Japanese
script cannot fit, reports the loss and captures the DS original without
transliteration. After SNES movement/save/reload and JP DS movement/save/reload,
a separate fresh process reads all eight records (128 bytes) exactly equal to
the native Japanese source. Valid Japanese DS names no longer trigger a version
warning. Japanese Super Famicom remains unverified; names do not authenticate region.

Native JP early/mid/late and New Game+ samples have explicit USA native ancestry,
plus an independent Japanese opening from an erased cartridge. English/Japanese
modes, USA↔JP cross-loads, four paired T1 points, six converted early/mid/late T2
cases and both New Game+ legs are recorded. The kana point has zero native event
residuals; seeded points retain their ancestors' classified residuals. New Game+
SNES rock availability uses the same exact native recomputation qualified in M32.

Converted JP play includes Japanese Robo dialogue/party UI, the title-menu Arena,
and native save/fresh reload. Detailed boundaries, failed attempts, screenshots,
checks and session shutdown are in the JSON; private artifacts remain under
`local-data/runtime-probe/versions-20261025/m33/`. JP captures use a private,
ROM-mapped `+0x20` globals helper. The product harness's USA-only automatic world
entry guard is unchanged. Independent full JP campaign replay, wireless, hardware,
other revisions/hacks and cross-platform CI remain unverified.

Japanese SFC was qualified later by [M36](japanese-sfc-validation.md), with an
explicit SNES codec choice; the earlier SFC limitation above is historical.

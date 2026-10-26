# Japanese Super Famicom (M36)

The owner-dumped retail JP SFC revision 0 is supported with an explicit SNES
version choice. The [ROM map](../../data/snes_japan_span_mapping.json) classifies
all 155 structured USA evidence spans: 94 exact, 52 relocated equivalents and
nine different UI/name routines. The eight serialization regions, slot/checksum
layout and `1FE2` title gate agree. All 25 compared gameplay-table spans match,
including character templates, equipment masks, item effects and every property
and target record referenced by the 124 shared tech controls. Unused table tails
and the combo sentinel are classified. The normal equip permission routine is
identical except its bit-table address; no ordinary J/U equip restriction
difference exists in that path. Arbitrary TAS/glitch execution was not audited.

JP naming has two 96-entry kana keyboard pages, five glyph positions plus a
terminator, voiced/semi-voiced forms and `魔王`. The renderer uses fixed 12-pixel
advance and `FF` blanks. USA/JP name bytes overlap with different meanings, so
`--snes-version usa|japan` chooses the codec; omission assumes USA and warns.
Unknown codes stay provisional. JP non-ASCII names going to USA/EU DS retain
individual target names with a reported loss and exact sidecar return; shared
ASCII blanks/digits/punctuation transfer. `--ds-version japan` enables Japanese
name transfer to JP DS. The DS template still owns language. Retained names are
explicit owned writes so a bound original can return into a different template;
unchanged native fallback bytes, including padding, are preserved exactly.

The [version-specific corpus](../../data/snes_japan_corpus.json) records early,
midgame, late and New Game+ descendants of USA native ancestors, each loaded,
played, saved and freshly reloaded on JP. A reciprocal JP-written midgame save
loads/resaves/reloads exactly on USA. An independent erased-cartridge JP opening
writes custom `いロノ` and `ぱ`, plus native kana/kanji defaults; its first save
and fresh reload qualify the name mapping without a USA ancestor. Thirteen
version-declared pairs pass bidirectional T1; the nine historical event residuals
match their ancestors, the three NG+ pairs retain the USA M13 `060`/DS-only `1FB`
residuals, and the independent Japanese openings have zero event residuals.
A final-code sweep passes 24 early/mid/late/NG+ converted load/save/
fresh-reload cases across USA, EU and JP DS in both directions.

Played returns restore all 48 SFC name bytes through USA and JP DS. Opposite
DS-origin returns restore all 128 DS bytes after SFC play, including different
DS templates. A converted SFC return completed Japanese Gina dialogue/200G, won a Guardia
Forest battle (+6 EXP/+2 TP), saved and freshly reloaded with every captured
region exact, 630G and all 48 original name bytes intact. Detailed artifacts,
checks, attempts and qualifications are in
[the validation JSON](../../data/snes_japan_validation.json); raw sessions remain
under ignored `local-data/runtime-probe/versions-20261025/m36/`.

The Python browser API accepts version fields and has CLI byte-parity tests.
Page version controls, the inspection bridge and support wording remain
design-owned. The page still advertises USA SNES support; no web design files
were changed or page published/deployed by M36.
Independent full JP campaign replay, hardware, other revisions/hacks, exhaustive
semantic comparison of localized code and cross-platform CI remain unverified.

# M42 core correction checkpoint

Status: partial implementation, not milestone completion. Machine-readable detail:
[data/m42_validation.json](../../data/m42_validation.json). No emulator was used.

Regression tests first reproduced silent loss of re-equipped DS-only gear and
unchecked DS map `214` in the primary and secondary location tuples. The gear now
returns to the bag or appears as an explicit capacity loss. Bound return plans
clear template-only DS entries and omit displaced template gear; captured counts
plus captured equipped pieces define the returning set. A public direction test
returns onto another template with seven armor copies and an unrelated exclusive
key, obtaining exactly three captured copies and no inherited key.

The USA ROM keyboard at `FF:C9AC` contains all eight missing bytes. Font planes
`FF:2060 + code*24` identify `E0=/ E5=( E6=) EA== EB=- EC=+ ED=% F3=#`.
Both Japanese SFC keyboard pages (`FF:C7D6`, `FF:C836`, 96 entries each) have zero
codes missing from the existing Japanese decoder. DS ASCII lookup `0203D4C8`
and glyph reader `0203D49C`, applied to `msg/big/msgcmn.fnt`, confirm all eight
glyphs. `system.msg` row 5 offers `/ ( ) -`; `= + % #` are font-representable
although absent from that naming keyboard row. No fallback is needed.

SNES `C0:0066` dispatches IDs from `1F0` to the world engine; `C2:274D` masks to
nine bits and indexes the eight pointers at `C6:FD00..FD0F`. DS ROM WorldMap data
has eight Map/Event files, not a ninth overworld. Campaign admission now rejects
any tuple outside `000–1F7`, including all added DS field IDs. DS world working
copies contain entrance coordinates and modes, not map IDs. Exact Lost Sanctum
entry/exit script tracing remains open; no added map is allowed meanwhile.

SNES clock `C2:85AE` cascades six counters and sets overflow after 99 hours.
DS ARM9 `0202C95C` advances the 64-bit game clock at game+117C and clamps it
to `0x57E04` (359,940 seconds = 99:59:00); getter `0202CA08` applies the same
bound. Native DS therefore cannot exceed the SNES limit. The campaign refusal for
400,000 seconds remains, now leading with the actual clock cause. The guide now
restricts over-limit clamping/restoration to ordinary player-only profiles.

History loss reports now have one entry per family, each matching its capture
key (so required-sidecar policy remains usable), with names/counts and no raw byte
dump. Item names come from the established table identities in `steam_tables.json`.
No-sidecar notes count template DS-only bag types/pieces and equipped pieces, plus
history region sizes. Root-cause messages precede generic campaign guard text.

The six public refusals were reproduced against the fair-pre corpus template:
Enhasa s1/s3 have Ayla count 8 and mask 00; GameFAQs 18311 has Frog count 2/mask FF.
Whether native play can write these combinations remains unverified, so checks
stay strict. GameFAQs 18394 s1–3 have many counts outside 1–99 and half-empty bag
entries; refusing those malformed inventories is consistent with the ROM quantity
cap. Full native validity of these public files was not tested.

Owner DS s1 → fair-pre SNES → original DS template has zero changed bag bytes
and exact membership/counts. The reported 28-byte order case needs its precise
destination template; a general original-position capture was not added.

Still open: exact reproduction/general DS-only order restoration; native symbol display;
clear-count `D54..D55` capture and Arena `2137&02` capture. Existing evidence calls
D54 a u16 clear count, separate from the title gate. Arena script 667 tests bit
02 at A54/B49; its producer/meaning remains unconfirmed, and current capture masks
exclude it. Both deserve further capture review. Sidecar discovery/absence wording
belongs to CLI-UX; core restoration entries expose applied-value counts, but core
cannot discover a missing companion file. No new in-game behavior is qualified.

Validation: T0 exit 0; 4,652 passed/5 skipped with private data and 3,343
passed/1,314 skipped without it, both at 100% coverage. Release checker:
`passed=true`, `complete=true`, 1,040/1,040 cases; no frozen cases changed.

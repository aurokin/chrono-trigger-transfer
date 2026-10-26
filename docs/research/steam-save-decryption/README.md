# Steam Archive Research — Deferred

**Current M37 work:** see the [outer container validation](../../implementation/steam-container-validation.md).
The archive account below is historical; native controls are pending herb availability.

Steam is a supporting research corpus, not a supported conversion format or an
active delivery track. The current product is SNES ↔ DS transport; the PC (Steam)
release is a candidate for later work under
[more versions](../../../plans/project-completion.md#later-more-versions). See the
[roadmap](../../overview/roadmap.md) and [deferred extensions](../../future/phases-and-architecture.md).

## What was established

The recorded archive pass used an executable-derived key schedule from the
local ChronoMod reference to decrypt 44 Steam slot files, `meta.bin` and
`common.bin`. Most slot files were 7,896 bytes before decryption and 7,888 bytes
after removing the eight-byte header. The localized
`X12_dreamsepilogue.bin` was 7,904 → 7,896 bytes; it must remain an explicit
outlier in fixed-offset comparisons.

The decrypted archive exposes character and vehicle names, a fixed seven-record
table at `0x0433` with stride `0x58`, and a roster-like vector plus packed words
near `0x0B10`. Those structures are candidates, not confirmed character or party
semantics. Decryption does not establish a valid edited-save round trip.

`meta.bin` has a readable `slotInfos` prefix followed by a binary tail.
`common.bin` decrypts to a small unresolved payload. No controlled live Steam
save set was acquired during the recorded pass, and `key.save_%02d` behavior
remains unobserved. Historical Linux/Proton paths below describe that pass,
not the current machine.

## Read in this order

1. [Blocker ledger](blocker-ledger.md): what remains unresolved and why.
2. [Initial field map](initial-field-map.md): outer container and text anchors.
3. [Candidate structures](candidate-structure-notes.md): chapter-pair observations.
4. [Record table](record-table-notes.md): refined seven-record and packed-word geometry.
5. [Restart protocol](plan.md): prerequisites and tests if this work is selected again.

The [DS/Steam alignment](../ds-steam-gate-alignment.md) retains an early
cross-version correlation. Later independent DS evidence identifies `0x0D41`
as a joined-character mask; the Steam field remains provisional.

Raw saves, the executable, extracted payloads, scripts and reference checkouts
remain ignored under `local-data/`. None of these findings expand shipping
write ownership or authorize a Steam implementation.

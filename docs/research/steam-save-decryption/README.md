# Steam Archive Research — Historical

This is the historical archive investigation, retained for provenance. The later
[container validation](../../implementation/steam-container-validation.md) and
[CLI validation](../../implementation/steam-cli-validation.md) supersede its
unresolved container questions and deferred-track status. Current admission and
remaining platform limits are in the [operator guide](../../implementation/operator-guide.md#experimental-steam-cli).

At the time of this pass, Steam served as a supporting research corpus and was
not a supported conversion format. The observations below describe that earlier
boundary; they do not define the current planner's write ownership.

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
remain ignored under `local-data/`. These initial findings alone do not expand
write ownership; the later validation records establish the bounded Steam implementation.

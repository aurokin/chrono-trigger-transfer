# M42 DS gate repair — November 15, 2026

**Working gate fix; broader audit incomplete.** [Machine evidence](../../data/m42_dsgates_validation.json).
Base `1a79029ed70a60d768330d5abb1d0d2eec54b1ca`; private evidence is under
`local-data/runtime-probe/audit-20261115/fix-dsgates/` in the main checkout.

The campaign previously kept `1FB` entirely from the DS template. A first SNES
trip after the Black Omen scene therefore missed the DS gate flags. Without a
bound marker capture, it now derives `1FB&0A` from shared event `0CC&02`:
set both bits when that flag is set, otherwise clear them. Other marker bits,
DS dungeon chests and DS quest progress keep their existing ownership. Bound
history still overrides the derivation; New Game+ still initializes `45` and
its cycle regions under the existing guard. Plans report a derived assumption.

Every native corpus save agrees with this predicate, including first-cycle M15,
public New Game+ saves, USA/EU/JP and field saves. Paired differential tests now
check the full `1FB` byte. Synthetic tests vary the counter independently of the
emergence flag and exercise bound-history precedence and unowned progress.

T3: `srm_side_quests2_s1` (D5) onto `fair_pre`, no incoming sidecar, enters the
600 A.D. gate at (115,28), map `28E`, then village `249`. Arrival dialogue and
monster first-visit rejection play as in the retained native D5 control.
`fixed-01` retains the screenshots, inputs and outside in-game save.
`fixed-reload-01` fresh-loads that save at (115,28), with exit 74 still enabled
(`B90D5B8E02001100`); all mapped regions match except the eight documented
opaque character bytes cleared on boot. The attempted bound SNES return exits2
because return tuples retain `28E` (the separate FIX-CORE-3 area-guard issue).
A separate D3 conversion starts with `1FB=00`; boarding the Epoch plays the
Black Omen emergence, and live captures change `1FB:00→0A` while the counter
stays D3 and shared `0CC` becomes `03`. This disproves deriving the bits from D5.
The midgame counter-60 conversion and its paired native DS control both have
600 A.D. exit 74 disabled (`390d5b8e02001100`).

Release freezes changed only for `campaign-snes-to-ds-srm_side_quests1_s2`
and `campaign-snes-to-ds-srm_lavos_s1`: absolute `44B` (slot `423`, event `1FB`)
changes `00→0A`; checksum byte `28` increases by 10. Old outputs reproduce their
original frozen hashes; new hashes and byte differences are recorded in JSON.
All 1,040 release cases pass after that explicit refreeze. T0 exits 0:
4,782 passed/5 skipped with private data, 3,391/1,396 without; both 100%
coverage. Leak scan passes. All owned sessions are stopped, ports free.

Unfinished: exact ROM setters/readers for both bits; exhaustive classification
of the other `1FB` bits and `1FA&09`; completed-SNES Vortex play and its clear
prerequisites. Existing ROM evidence identifies `021–02B` as DS treasure history,
`1FA&08` as the DS Black Omen scene latch, `1FA&01` as an ending flag, and `1FB=45`
as the DS clear/NG+ initializer; unknown bits remain opaque. No quest progress
is granted. Arena and existing derived Extras/name/movie/tech registries retain
their established rules. Another automatic Extras gap was observed: native movie
high byte `20AD` becomes `01` by BD and `03` by CF, while the campaign derives
only low byte `20AC`; that gap is recorded, not fixed in this event-only change.

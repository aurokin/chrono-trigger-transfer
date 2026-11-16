# M42 Vortex exit and capped-clock corrections

November 15, 2026. [Machine evidence](../../data/m42_vortex_validation.json).
Private reproductions and runtime sessions: `local-data/runtime-probe/audit-20261115/fix-vortex/`.

The original-bound `play-dsonly4/vortex-inside-reload/frozen/vortex-outside.sav`
now converts to Enhasa Final Battle SNES slot 1 using the original
`vortex-d6-unlock.sav.saveconv.sidecar.json`. Previously the clock binding refused
359999 → 359940, then world admission refused mode 128. Both defects are fixed.
SNES → DS now writes 359940 to the timer and mirror, reports the clamp and captures
excess seconds. New captures restore 359999 on return. Legacy bindings accept an
exact native cap (DS 359940, SNES 359999) despite a larger exported clock;
below-cap regressions, EXP regressions, platform/slot mismatches still refuse.
Campaign admission permits this specific captured clock loss.

The hash-checked USA DS ROM was decoded again (`rom-proof.py`, `rom-trace.txt`):
opcode 31 at `021248A4` sets extended-byte-0 bit 7 and clears bit 6 on first wait;
`0210C5D8` acknowledges through bit 6, and completion clears both at `0212490A`.
Field initialization clears mask C4 at `02121BCC..02121BE0` before dispatch.
This is a DS input handshake, not a world-map selector or persistent quest flag.
World mode dispatch uses active+27C, initialized by `02100494`; bit 7 can remain
serialized after Vortex exit (the prior never-converted native control proves it).
SNES opcode 31 at `C066BD` instead tests live input `$00F8/$00F2&80`
(rechecked against its ROM and the rescue-scene record). No corresponding SNES
saved latch exists in the extended block; SNES output
carries the shared world location/events and keeps its native save encoding.
Only 00/01/80/81 pass the extended-byte world guard; other bits remain guarded.
Inside Vortex primary map 298 still refuses, including with the original binding.
See also [earlier complete control-flow evidence](../../data/ds_field_route_residue.json).

The census reads every slot in 88 DS corpus/frozen-play files: 118 checksum-valid,
146 invalid/unused, none missing. Modes 204A: 2/3/5; 2050: 0/2;
2129: 00/01/80/81. All 70 world slots pass campaign save-kind admission;
two retain bit 7. The remaining valid slots are 42 shared fields and six DS-only
areas. Field route modes are not world modes; DS-only primary locations remain
legitimate refusals. No additional neighbouring-mode admission change is needed.
DS save count already clamps to 99 and captures larger values; equality at 99
passes binding. Both platforms cap EXP at 9999999, so valid native EXP does not
suffer the unequal-cap problem. Level caps at 99 and is not a binding marker;
remaining EXP is also not a marker. ROM addresses and regression checks are in JSON.

SNES runtime session `snes` loads every mapped region exactly, walks world X142
→141, saves count 14→15, freezes `walked.srm`, then `snes-reload` freshly loads
with every mapped region exact. Its bound return to DS preserves inventory,
all decoded character fields, names, party, shared events and captured progress.
Exactly eight slot bytes differ: checksum 0/1; primary X at 42A and X×8 copy2052;
save count D48; movie20AD 00→03 (existing Epoch/Ocean Palace derivation);
input latch2129 80→00; timer mirror21E8 33→04 (359987→359940 normalization).
No captured history bits are lost; movie history only gains two proven bits.
Both owned sessions are stopped; port56060 is free.

T0 and release qualification results are recorded in JSON. No release freeze was
edited. Limits: USA ROM runtime only; no physical hardware, other emulators,
new EU/JP runtime replay, complete Vortex campaign, or independent native
maximum-clock save. The native DS cap rests on ROM producer/getter evidence.

# Steam prison and Factory residuals

October 27, 2026. **The 30 residuals remain unresolved on Steam; experimental
ownership and counter gates are unchanged.** [Evidence](../../data/steam_prison.json)
reproduces all 30 values from 21 hashed pairs, checks 44 archived Steam saves
and 82 checksum-valid DS slots, and records 55 DS accesses to the differing
masks. Twenty-six attempts at the 13 unsampled checkpoints still refuse in
the two experimental directions. No conversion code or frozen case changed.

**What the DS bits do:** `190&10/20` are interaction latches shared by pairs
of objects in script `1BD`; scripts `1BF/1C0` clear both on entry. `190&40`
and `191&08` belong to script `1BC` object 25's route state. `191&01/02/04`
control script `1BD` objects 15–17 separately from their `19B` loot flags;
`1BC` clears the three on entry. `199&02` belongs to script `199` object 2's
interaction, while `199&08` belongs to script `1BC` object 29. Precise actor
names and the downstream object calls remain unassigned. These are distinct
script states, not a disposable scratch family. Factory `58&20` is set by
script `2A`, object 9, on its `local06==08` console branch; object 11 tests it
on initialization. Completing the Factory alone does not establish this bit.

**What the executable proves:** build `11890051` maps event index `i` to
runtime `root+110B0+4*i`, snapshot `+800+4*i`, and payload `+201+i`.
Opcodes `16/65/66` implement the corresponding banked tests and bit writes
for the operands examined. Direct prison engine branches use `190&04` on
map `47` and `191&40/80` on map `48`; those masks are outside the residuals.
The loader at `5606E0` fetches `Game/field/atel/Atel_%04d.dat` into script
memory. No Steam prison/Factory script body was recovered from the executable;
other Steam game files were not read. Generic handler parity cannot establish
those scripts' parity. The native office interval clears `190:27→07` and
`191:C6→C0`, consistent with DS entry resets, without proving which Steam
actions caused them. Archive representability also cannot establish consumers.

**Extended-script handshake:** DS opcode `31` dispatches to `021248A4`,
which uses bits `80/40` of extended byte 0 for its input-wait handshake.
Steam opcode `31` dispatches through `5621CA` to `566360..566464`; this
complete handler has no calls or direct extended-byte access and instead
reads per-object state. Steam's object initializer clears the same low-byte
mask `C4` at `560DBA` before initial object dispatch, preserving bit 0;
all 256 byte values were checked. The snapshot/serializer carries all 80
extended bytes without masking. This establishes a platform-specific command
implementation and a shared initializer clear, not universal absence of bit 7,
a new normalization policy, or acceptance of DS latch values by Steam.

T0 exits **0**: ruff, basedpyright, xenon; private pytest **4,317 passed,
5 skipped**, absent-private **3,010 passed, 1,312 skipped**, both **100% line
and branch coverage**. Release check **1,040/1,040**, `passed`/`complete` true.
Reproduction scripts, bounded code traces and logs remain in ignored
`local-data/runtime-probe/pending-20261025/steam-prison/` in the main checkout.
The task report records an accidental overbroad tool-output dump during research.

Unverified: Steam branch-specific semantics and matched histories, the whole
fresh-load call graph, converted-output acceptance, and gameplay. No Steam,
game or emulator session ran. Next evidence requires isolated native interaction
controls, or separately authorized inspection of the specific Steam scripts.

# Steam prison and Factory script equivalence

October 27, 2026. **The 30 residual records use ten shared script-state bits;
the experimental gate now includes eight additional sampled counters.**
[Evidence](../../data/steam_prison2.json) pairs every examined reader/writer and
records hashes, resource offsets, branch checks and qualifications. This resolves
the encoding/consumer uncertainty in [STEAM-PRISON](steam-prison-validation.md).
The native routes still have different histories; their exact causal actions
were not replayed. No event value is normalized to the paired save.

**Recovery:** executable build `11890051` loads decimal-numbered
`Game/field/atel/Atel_%04d.dat` resources through `5606E0 → 59A9C0 → 4B9DD0`.
Its archive initializer at `4B9A40` opens `resources.bin`; following its index
and decompression code recovered 648 numbered Atel files, 645 with valid function
table envelopes. The copied archive's SHA-256 is `09914bf4…31653c7e`, matching
herb's installed file. All assets, extracted scripts, archive transform material
and disassembly remain in ignored main-checkout
`local-data/runtime-probe/pending-20261025/steam-prison2/`. Only filesystem reads
ran on herb; Steam, the game and emulators were not started.

**Comparison:** scripts `02A/199/19B/1BC/1BD/1BF/1C0` contain the 55 previously
recorded direct accesses to the differing masks. Four scripts are byte-identical
to DS. All seven compare across **400 complete function spans and 532 relative
branches**, including object/function aliases. Six relocated branches still reach
the corresponding commands. Four inserted `FD` commands copy actor position and
facing; one inserted `FF` command runs a transition. Script `199` also changes an
input command and a presentation coordinate after its bit write. Those differences
do not change the examined event indices, masks or conditional bit-write paths.
The scratch decoder corrects `2D/FD` to two bytes and `E6` to five, with engine
evidence and branch-target checks; span alignment alone was insufficient.

**Per-bit decisions:** `190&10/20` are shared paired-object interaction latches
in `1BD`, cleared by `1BF/1C0`. `190&40` and `191&08` share `1BC` object 25's
route state. `191&01/02/04` independently track `1BD` objects 15–17, apart from
their loot flags; `1BC` clears them on entry. `199&02` tracks script `199`
object 2's interaction, while `199&08` tracks `1BC` object 29. Factory `58&20`
has identical console/consumer functions: DS `418/445/4C3` correspond to Steam
`41C/449/4C7`. Its setter still requires `local06 == 08`; completing the Factory
does not imply it. Carry each source value exactly. Player-visible actor names
and matched-input causes remain unassigned.

**Handshake:** shared prison script `1BC` uses opcode `31` at `A3D`; Steam
script `199` additionally substitutes it for DS `2D` at `2F1`. DS `31` uses
extended byte 0's `80/40` handshake; Steam's complete handler instead reads
interpreter/actor state. Steam's initializer clears `C4` before object dispatch,
including bit 7; its serializer carries the byte without masking. Across complete
decoded spans, no explicit extended-byte-0 bit-6/7 writer was found. This scan
leaves 27 Steam and 23 DS spans elsewhere undecoded and does not prove universal
absence. Conversion still preserves the byte exactly; no new normalization rule.

**Implementation:** first-cycle sampled `27/2D/2E/33/34/37/3C/4C` join the existing
gate. Intermediate counters, mismatched field locals, vehicles, NG+ and exclusive
state remain refused. Reverified: 21 original pairs, 44 archives and 82 DS slots.
Of 26 formerly counter-blocked attempts, **21 plan successfully; five refuse
because field locals differ**. Planned outputs preserve the four examined event
bytes and extended byte 0 exactly, Steam unowned bytes, and DS unselected slots.
Generated tests cover both values of all ten bits, the new counters, nearby
unsampled refusals and retained locals guards. CLI/browser and frozen cases stay
unchanged; later M39B pairs are outside this evidence scope.

T0 exits **0**: ruff, basedpyright, xenon; private pytest **4,352 passed, 5 skipped**;
absent-private **3,045 passed, 1,312 skipped**, both **100% line/branch coverage**.
Release check **1,040/1,040**, `passed`/`complete` true.

Unverified: native load/play/save/fresh-reload of the new planned outputs,
matched-input histories, all VM/indirect accesses, the whole load call graph,
later campaign, opaque locals and global/container/Cloud state. The script proof
supports this internal experimental expansion, not production Steam support.

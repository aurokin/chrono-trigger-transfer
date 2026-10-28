# Steam M39D — natural Denadoro continuation

October 27, 2026. **Partial result; M39D remains open.** The exact M39C Tata
`5D` manual save continued naturally through six Denadoro encounters, without an
observed KO. Native Shelter/Potion healing, Fire and Fire Whirl were used. Lower
river navigation, disabled commands, inventory swaps and timing/target mistakes
remain retained. No converted input, bookmark/Resume, save or memory edit entered
the chain. Read-only actor positions and SNES collision planes guide normal input.

**Qualified field save:** map `95` `(59,10)`, C/M/L levels 13/13/12,
full HP 232/200/205, MP 26/32/25, 8,286G, time 14:14. Application close,
new process and manual slot 1 load reached
the same field and menu. The [JSON](../../data/steam_m39d_validation.json) records
hashes and exact resume steps; one entry appends to the
[corpus](../../data/steam_corpus.json), with all earlier entries unchanged.

**Comparison:** 1,600 enumerated semantic values: 1,478 matched, 92 player
variance, 30 unknown. This is a mixed field/world pair against native DS Tata `5D`,
with independent histories; equal counter/party does not prove equivalent local
state. DS→Steam produces an offline plan; Steam→DS refuses because field locals
differ. No gate or code changed; neither output has been played in M39D.

**Resume:** `steam-m39d/snapshots/denadoro5d-savepoint.tar.gz`, manual SHA-256
`0bf9eb894323a7a64a70769403664e5a50aff6a279b8e213901fdcb0ce7265ce`.
Continue southwest toward map `8F`/cave `97` and Masamune. Two attempts won the lower
three-Ogan/Freelancer encounter and the first Masa/Mune phase, then lost to the
fused boss. On the retry, three explicit “Whirlwind energy dissipated” messages
verified Wind Slash interrupts; a later missed window and input-helper failure
delayed recovery. No later qualified manual save resulted. These native control
failures establish no converter defect. Frog/Magus/prehistory, Epoch, V1/V2 and
converted-output play remain unverified. Private evidence:
`local-data/runtime-probe/pending-20261025/steam-m39d/`, herb
`~/workspace/ct-m37/m39d-20261027/`.

**Cleanup verified:** every test save was moved into retained evidence. Restored
prefix and original backup both hash to `5378581e…ef7ff2f`; all 27 file entries
match. Owned game/input processes stopped; original Steam PID 98468 remains
OFFLINE with Cloud ON. All 476 remote evidence files were copied and hash-verified.
T0 exits 0: ruff, basedpyright, xenon; private pytest 4,422 passed/5 skipped;
absent-private 3,115 passed/1,312 skipped; both 100% coverage. No DS session
was started. Whole-payload/opaque/local/global parity, NG+, Cloud sync and haste
remain unverified. No conversion-code change; release check not rerun.

# Steam swarm integration — SW-INT

October 27, 2026. **Experimental offline integration; no new native acceptance.**
[Evidence and ordered herb checklist](../../data/steam_integration.json) reconcile
SER, TABLES, EARLY, LATE and EXTRAS. Private inputs, probes, outputs and check logs
remain in main-checkout `local-data/runtime-probe/pending-20261025/swarm-int/`.
No game, Steam, emulator or remote session ran; M39C retains herb ownership.

The version-3 layout now derives from the serializer's 230 descriptors, covering
every logical byte, including relocated suffixes. Unknown members remain unowned.
Names use complete u8 byte lengths with UTF-8/NUL/bounds validation; writes still
require each individual byte length unchanged. `steam_common` reads plaintext
version 15, the framed 27-byte body, NG+ unlock, selected index and big-endian
gallery mask. Default selection requires menu mode and volatile index; common
alone cannot explain the M38B default. Globals/options/meta stay read-only.
Clear-save generation (`R+0E`) and ending completion (`R+12`) are independent,
confirmed native IR fields. Resource writes preserve them; neither is DS ordinary
save count or a unique cycle identity.

Bidirectional tables cover all 347 item rows, 124 tech descriptors and seven
characters. Admission uses reviewed named rows, excluding dummy/unknown IDs,
Arena consumables and identified placeholders. Both directions validate base,
gear and stored effective stats, then recompute all ten derived fields using the
confirmed normal-domain DS formulas. Stale source stats still refuse. All seven
records, growth baselines, totals and countdowns travel intact, including Magus's
native Steam 7,940 versus DS 9,200 remaining EXP; recruitment is not synthesized.

Story ownership now uses explicit extended masks. FD05/06/07 bytes 2–4 must be
zero; DS byte 5 must also be zero. Steam byte 5 permits only mask `07`, retained
locally. Extended 0 carries only shared save-point bit `80`; port bits remain
local. Reviewed Sanctum/Vortex/shared-latch/stash masks copy source-exact mutable
state; unknown masks and indices `25–27` hex remain template-owned. All 343
shared treasure records qualify the chest map, including event bytes `21–2B`.
Only native-sampled `4D/4E` join the counter gate; the JSON lists all 50 early and
57 late producer rows individually. Other late counters and NG+ remain refused.

Blackbird owns only extended `0E&80`, separate from Arena `0C`. A live stash
requires all twelve u16 item IDs representable, even when absent from the bag.
The played-return sidecar restores the captured DS Arena record and script masks,
shifting nonzero training clocks by final DS seconds minus original DS seconds;
timer mirrors follow ordinary shared time. Inside-Arena sources and clock overflow
refuse. DS endings-seen history remains a guarded first-cycle bitset union.
Steam-only `ext5&07` and `ext0&04` return through the bound sidecar only with the
original completion-counter tuple; target bits survive. Transient DS handshake
bits stay template-owned. Neither snapshots nor matching counts authenticate a cycle.

All thirteen packed vehicle fields have explicit counterparts. Bounded walking,
parked and active Epoch state accepts only the documented state/selector/flag/map
domain; field state 2 does **not** require aboard bit `40`. Dactyl transitions,
boarding/disembarking, unknown flags and unused records refuse. Counter and
field-local gates still apply, so this does not admit native late Epoch checkpoints.
The proposed initial-NG+ predicate is diagnostic; N1/N2 must qualify reset,
independent counters, roster/gear and second-cycle descent before admission.

Generated checks exercise dynamic layout, read-only globals/counters, full maps,
extension gear with HP earrings/Third Eye/caps, masked set/clear preservation,
treasure, Blackbird stash, Arena clocks/history, port sidecars and refusal paths.
The 23 retained native pairs produce **39 offline plans and seven guard refusals**;
all 44 archives pass complete serializer coverage and exact container round trips.
Histories are independent; these are not matched T1 or native-load proofs.

T0: ruff, basedpyright and xenon pass; private **4,420 passed / five skipped**,
absent-private **3,113 / 1,312**, both **100% line/branch coverage**. Release check
**1,040/1,040**, `passed` and `complete` true; no frozen-case changes. The released
DS/SNES converter, CLI, browser, profiles and release checker are unchanged.

The JSON's fourteen ordered native checks name exact retained inputs/hashes,
steps, pass criteria and missing native acquisition prerequisites. Start with
returned baselines, `4D/4E`/Arris, globals, gear/progression and port setters; then
chests, vehicles, L1–L4, Arena/extras and N1/N2. A refusal never authorizes bypassing
a guard. Native converted gameplay, special effects, late/NG+/vehicle consumers,
opaque locals, variable-length writing, installation and Cloud remain unverified.

# Post-Hilt boundary candidates

October 10, 2026. Static research only. The active work remains the converted
summit returns and native DS Hilt control; this record adds no write ownership
or gameplay acceptance. [Machine-readable findings](../../data/post_hilt_static_candidates.json).

Original US SNES script `1A5` binds map `028`. Its object 8/function 1 contains
separate counter `6C` and `81` writes. Matching DS resource `Atel_0421.dat`
contains corresponding writes, but its live DS map binding and both paths'
reachability remain unverified. The earlier examination and later repair must
have separate native controls and persistence boundaries.

The repair branch contains removal operands for Bent Sword (`50`), Bent Hilt
(`51`) and Dreamstone (SNES `DC`, DS `500D`). The repaired weapon award uses
`52` elsewhere in the same function, alongside the counter `81` write. The
function also contains temporary party-removal paths. These observations do
not establish native removal outcomes, the complete called scene, party
restoration or the final saved-state contract.

The old ignored DS research decoder inherited the SNES two-byte length for
opcode `CB`. That split the DS repair operands into spurious instructions,
although the function still ended at an apparently valid boundary. Original
US field overlay 4 dispatches `CB` to Thumb handler `0212D98D`. The bounded
handler reads two operand bytes and advances the script cursor by three bytes
including the opcode. A scoped research decoder using length three decodes
all 56 function spans of this DS resource without errors; all 54 SNES spans
also decode without errors. Span alignment alone would have missed the error.

The correction is confined to an in-process copy used for this audit. Original
helpers, original faulty listing and failed audit versions remain retained.
The first audit failed to load a vendor library; the second selected battle
overlay 3 instead of field overlay 4 and stopped at its dispatch assertion.
The successful audit uses the original field overlay, ends its handler span
at the return before the literal pool, and retains the literal words separately.
No emulator access or input occurred.

A further bounded trace of the selected original DS overlay 0 follows the
`CB` service stub to its operation dispatcher. Its removal branch requests one
exact-ID inventory item, subtracts from the first positive matching record and
clears the ID when the count reaches zero. Missing items take the no-removal
path. These are static branch rules for the three repair operands, not observed
material consumption. Overlays 1 and 2 overlap the stub address; active overlay
binding, equipment relationships and saved native effects remain unverified.
The retained audit covers seven spans, 210 instructions and 25 literal pairs.
No product code, runtime state or write ownership changes.

Before implementing a later family, independently qualify ordinary native
sources, the examination scene, material acquisition, repair handoff and award,
all item counts and party availability, normal saves and fresh reloads, and
reachable no-repeat/receiving consumers. The broad counter census retains 43
decoder errors and cannot establish a complete campaign route. Default story,
key and party-availability ownership remains unchanged.

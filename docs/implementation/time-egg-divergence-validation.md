# Time Egg divergence validation

October 25, 2026. [Question](../../plans/playthroughs.md#time-egg-divergence-root-cause-october-25) ·
[Evidence](../../data/time_egg_divergence.json).
Scratch: `local-data/runtime-probe/pending-20261025/egg/` in the main checkout.

**No converter defect.** M18 #7 compares different active parties. Their Gaspar
dialogue branches consume different inputs; the fixed movement sequence then
misses Gaspar and the save point in the native control. The converted run gets
its **first** Time Egg. Both original D3 saves lack the item and the award flags.

The source is the native DS `m15-d3-time-egg-pre-award.sav`; the SNES control is
`enhasa_thetimeegg_s1`. Both start on world `1F6 (145,51)`. Conversion preserves
the source's keys, locations, roster and relevant events in both directions.
The only event-buffer differences are the documented Blackbird stash encoding
at `0BB..0C6`. The native SNES control independently has a Clone and different
history, stats and party; it is not an identical-state control.

Both ROMs use End of Time script `11B`, Gaspar object `1C`, function 1.
On the shared path (`0AB & 20` clear, counter at least `CB`), `0D8 & 01`
records the first conversation, `& 04`
the follow-up call, and `& 02` the award. With `& 04` set and `& 02` clear,
Gaspar calls object 0/function 5. It adds SNES item `D9` (DS `500A`) and sets
`07C & 01` and `0D8 & 02`. The gate does not test inventory presence.
`D3` is set by the North Cape script `196`; the Epoch script `128` sets `D4`.
Neither counter proves possession. JSON records exact script offsets and ROM hashes.

Both unmodified baselines replay the original 191-step prefix and 422-step
continuation. All eleven checkpoint and endpoint RAM regions reproduce M18
exactly; the converted frozen Egg save is byte-identical. The first conversation
finishes at step 127/frame 9,500 with Marle/Lucca/Magus, but step 144/frame
10,380 with Magus/Ayla/Lucca: the latter selects extra Magus/Gaspar dialogue.
At step 137, `up:16` moves the native leader while the converted run is still
in dialogue. At step 222, A at `(30.484,22.684)` fails to start the native
award; A at `(30.234,22.559)` starts the converted award. Native ends off the
save point, `1CF=40`, with save count 50 instead of 51; converted ends on it,
`1CF=80`, with one Egg and the award flags set.

The clean interventions replace only the nine-byte converter-owned roster and
the selected slot checksum, then replay the same complete script:

- Native save + converted party: gets one Egg and saves.
- Converted save + native party: misses the award and save, like native.

The inherited `0CC & 01`, `0D8 & 10`, stash, Clone and other history stay each
input's own. The outcome follows the party. Earlier interventions that also
normalized unselected checksum entries are retained and excluded from this proof.

Repositioning the unmodified native SNES run and talking to Gaspar awards its
first Egg; an in-game save and fresh reload retain it. SNES D3 → DS and native
DS controls also complete their first award, save and fresh reload. These DS
extensions use observed navigation and predicate watches, not an identical
full-route script. Reload reports retain native position/DS load rewrites;
the qualified checks require exact item, award-event and identity state.

Conversion code and frozen release cases are unchanged. T0: ruff, basedpyright
and xenon pass; private **4,220 passed / 5 skipped**, absent-private
**2,913 / 1,312**, both **100% coverage**, real exit codes. No release check
was required for this evidence-only change. Full Death Peak/revival and RNG
causality remain unverified; this does not close the full-route M18 replay gap.
Future identical-input controls need matching active parties or predicate-based
dialogue boundaries. All owned sessions are stopped and retained.

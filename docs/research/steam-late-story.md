# Steam late story and New Game+ — SW-LATE

October 27, 2026. **Research only; keep the late/NG+ gates closed pending the
named native controls.** [Evidence](../../data/steam_late_story.json) records
243 selected DS/Steam scripts: 162 byte-identical files and 11,073 identical
function spans out of 11,253 paired spans. All 57 decoded counter writes in
`70..D6` agree; 47 are in identical functions. The ten changed writer spans
retain 158 corresponding relative branches, with their state, camera, audio and
dialogue differences recorded separately. This is bounded static evidence,
not native acceptance or permission to admit the entire interval.

| Family | Established evidence | Integration consequence / native control |
|---|---|---|
| Late platform state | Steam alone inserts `FD0A/0B/0C` at North Cape `196:81E`, Magic Cave `025:475`, Magus `0FD:715`. Handlers `569B1C/28/34` OR masks `01/02/04` into extended byte 5 (`1E6B+δ`). | **Do not copy DS zero over these Steam bits.** Propose target preservation and a cycle-bound Steam sidecar for mask `07`; consumer meaning remains unknown. Freeze before/after each producer and fresh-reload (`L1`). |
| Ocean Palace / Blackbird | Examined counter writers and event predicates agree. `10D` confiscation and `113` gear restoration functions match byte-for-byte. All twelve stash pieces use the DS u16 encoding: helmet/armor in events `0BB..0C6`, weapon/accessory in extended `44..4F`. `10D:181` sets extended `0E&80`; `113:B4D` DS / `B53` Steam clears it. | Validate every stashed item, including pieces absent from the current bag. Carry shared IDs directly. Own only `0E&80`; its lower seven bits remain Arena-owned. The current full-byte Arena exclusion would omit this shared latch. Play capture, chest orders and restoration (`L2`). |
| Time Egg / Death Peak | Gaspar’s award function and final revival script `043` match. Award sets `07C&01`, `0D8&02`; revival clears `057&20`, sets `057&40`, clears `07C&01`, sets `0AB&80`. | Carry flags, keys and party together; `D3/D4` do not prove Egg possession. Match parties before dialogue/revival controls (`L3`). |
| Side quests / Lavos / endings | Exact examples: Fiona campfire `048`, Geno mainframe `167`, future Sun Keep `162`, Ozzie `1DE/1DF`, Giant’s Claw `081`. Six Black Omen scripts set `D6` with corresponding writer functions. Endings also invoke native engine state changes. | Test actual quest consumers and both a normal and alternate ending (`L4`). Script equality does not qualify vehicles, locals or exclusive history. |

**The “resource upper bytes” are two independent counters.** With `R` the
parsed end of ten names, `R+0E` is incremented by the clear-data-save path at
`6B1D50`; `R+12` is the ending completion count, incremented at `6BADBC`.
Both cap at 99 and survive NG+ initialization. Snapshot/serializer paths establish
their separate one-byte storage. The old `R+13` u16 clear-count candidate is
wrong; the DS `D54` clear-count counterpart is `R+12`. Do not equate `R+0E`
with DS ordinary-save lineage: Steam’s examined increment is on clear-data saving.
All 44 archives have equal counters, explaining the earlier correlation; the
completed `29_dreamsend` has both 1, `1FB=4F`, and no active NG+ latch.

**New Game+ markers are now statically explained.** Initializer
`4B72F0..4B7470` resets the event/local banks and extended block, retains both
counters and magic access, then writes event `1FB=45`, extended `0=01`, and
event `1CF=10`. Clear-data saving also ORs `45` into `1FB`. Continuing an
existing cycle must carry its ongoing shared state; flipping markers does not
reproduce a native new-cycle start, which also processes equipment and roster.

A proposed initial-NG+ continuation rule requires consistent markers and bounded counts,
preserves Steam-only mask `07` and DS-only history under explicit cycle rules,
and leaves global title data template-owned. **Keep refusing until `N1/N2`:**
freeze ending → cancel/accept clear-data save → title NG+ → first world save →
second clear/cycle; independently verify both counters, the reset, converted
continuation and fresh reload. These counts/markers are not unique cycle IDs;
file-global title unlock/common/meta semantics remain unqualified.

Private reproducers, hashes and disassembly stay in main-checkout
`local-data/runtime-probe/pending-20261025/swarm-late/`. No game/emulator or
herb session ran. Three DS and six Steam spans remain undecoded globally;
two paired spans in the selected set are incomplete. Indirect accesses,
Steam-only marker consumers and all converted late/NG+ behavior remain unverified.

T0 exits 0: ruff, basedpyright, xenon; private **4,352 passed / 5 skipped**,
absent-private **3,045 / 1,312**, both **100% line/branch coverage**. Static
reproduction verifies 36 code assertions and 44 archive payload hashes. No
conversion code changed; the release check was not rerun.

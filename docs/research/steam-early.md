# Steam/DS early story script census

October 27, 2026. **Research only: event-write correspondence is established at
the recorded sites; uniform extended-state ownership and whole-range admission
are not.** [Evidence](../../data/steam_early.json) records all 512 event bytes,
4,069 access groups with native offsets/aliases, 50 paired counter producers,
645 script identities, port differences and the required native controls.
No source, tests, planner gates or release surface changed.

**Scope:** the requested numeric range is `00–6F`. `6F` is Ayla/prehistory;
Magus's castle is later (`8A` in the existing DS movie evidence). No shared
script producer here establishes `00–02` as a normal saved checkpoint.
The census scans later scripts too, without claiming they are reachable early.

**Decode:** the pinned Steam archive yields 645 comparable scripts; 474 are
byte-identical to DS. Corrected operand widths decode all 33,028 Steam and
32,998 DS function spans. Every one of 27,017 Steam and 26,942 DS relative
branches lands on a command boundary. This fixes misleading operand-as-opcode
hits in the older decoder, including Steam's conditional `C5` width. Span and
branch validity are structural checks, not proof of every handler or path.
The alignment records 26,842 corresponding branch checks and retains 40
exceptions plus native-only aliases; it does not silently call them equivalent.

**Main ownership finding:** the 80 extended bytes are not uniformly shared.
Steam `FD05/06/07` write extended bytes `2/3/4`; `FD0A/0B/0C` OR byte `5`
with `01/02/04` (`569AEF..569B34`). `11B`, object 9/function 1, adds `FD05`
on the End of Time `4A` path, conditional on runtime byte `root+693C` being
zero. Its cause is unassigned. All 23 native Steam pairs and 82 DS slots have
bytes `2–5` zero; older Steam archives exercise byte 2 (12 files) and byte 5
(22). Steam `16A:A1/A6` also conditionally sets extended `0&04`; DS-only
`11B` object 37 supplies an additional `0&02` handshake and `0E&01` setter.
Keep these separate from campaign flags. A conservative first-cycle expansion
can require bytes `2–5` zero on both inputs, retain Arena/NG+/locals guards,
and withhold nonzero port-state transport pending a specific sidecar policy.
Native controls must exercise the actual setters and fresh reload, not infer
their values from the counter.

**Shared events:** the recognized direct event-write signatures match across
all scripts. Fifty producer sites emit the same 45 counter values through
`6F`; 33 enclosing functions match after branch relocation, while 17 contain
port effects listed separately. No event-bit permutation is established.
Arris `A4&20/40/80` keeps its tile and set/clear effects despite moved
objects/functions and Steam's additional input sequence; do not swap `20/40`
by actor number. `1C` changes actor setup/visibility at counter `0C`, and
`14E/15C/16B` remove NPC readers of `05B`. Carry the recorded source values;
these changes do not justify clearing a byte or transporting unknown locals.

**Treasure:** all 343 records and 667 shared map indices match DS, including
extension-area records. Steam's loader expands six-byte records; the extra
item word is zero throughout. Its reader/writer (`5797D8/579AC9`) uses
event `1+(record>>3)` and mask `1<<(record&7)` for these records. The JSON
maps each flag to map, tile and item ID. Preserve collected/uncollected state;
the SNES-specific `21–2B` exclusion does not prove those chests absent on Steam.
Opening/reopening converted chests and extension-area gameplay remain untested.

**Integration limit:** derive candidate story targets from shared producers,
then qualify native continuations, prioritizing `4D/4E`, Arris and `6C→6F`.
Do not admit the entire range from this census alone. Computed engine accesses,
full inter-object reachability, the alignment exceptions, opaque locals and
port-state consumers remain unproved. No game, emulator or remote session ran.
Private tools, decoded assets, disassembly and complete comparisons remain in
main-checkout `local-data/runtime-probe/pending-20261025/swarm-early/`.
T0 results and reproduction hashes are recorded in the JSON.

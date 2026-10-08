# Live world-exit routing validation

The route helper now uses validated live entrance flags on the current world,
including entrances disabled in ROM defaults but enabled by ordinary gameplay.
Both preserved USA `1F1` saves route through western entrance record `2` to actual
map `087`, request music `02`, and return normally to `1F1 (31,65)`.
This qualifies navigation at those saves; it adds no converter or save ownership.

The [derived runtime record](../../data/live_world_navigation_validation.json)
binds the protocol, immutable inputs, clean implementation `09d5fa9`, core/ROM
identities, captures, action logs, screenshots and independent review. Raw saves,
ROMs, tables and captured buffers remain ignored under
`local-data/runtime-probe/live-world-navigation-20261008/`.

| Branch | Input SHA prefix | Boot | Actual entry | Settled observation | Final world |
|---|---|---|---|---|---|
| SNES original route | `e64a1ab5` | 604; all 10 mapped regions exact | `087` at 1118, one A | First screenshot is black fade; excluded visual claim | 1230 |
| DS route | `a8163a40` | 1960; all 11 reviewed, exactly the original eight cleanup triples | `087` at 2450, one A | 2630, bridge and party visible | 2724 |
| SNES settled-screen retry | Original immutable `e64a1ab5` | 604; all 10 exact | `087` at 1118, one A | 1298, bridge and party visible | 1371 |

Both original dry runs selected record `2`, sent no input and held their boot
frame. Independent native-table observations validate all 74 SNES records or
all 75 DS records against the qualified references, masking only enabled bit
`80`. Record `2` is disabled in ROM defaults and enabled live. The DS-only final
record is validated but excluded from the graph. The exact selected matcher
byte offset required by the guard is `14` on SNES or `16` on DS. No separate
raw pre-A matcher capture was retained.

The planner freezes one validated flag tuple for each search; both reachability
and graph expansion use it. Entry revalidates native identity, enabled status
and the selected matcher after the final neutral wait before every A. Synthetic
checks cover wrong/absent matchers, overlapping candidates, disabled entrances,
identity/count/pointer/span/alias errors, unstable reads, refreshed searches and
unexpected destinations. The USA DS ROM is hashed from the actual session
content before its first qualified snapshot.

At the captured boot, entry and final states, the full 512 raw event bytes,
44 raw tech bytes and six canonical player groups hold. Locations change
normally. All three processes are stopped, ports are free and every working
save still equals its immutable input. Projection fields not captured by the
harness retain input values; they do not establish live timer, count or whole
world-copy equality. These are captured-state checks, not every-frame proof.

The first SNES black screenshot is retained. A fresh settled-screen retry was
declared before its inputs and used ordinary `none:180` after entry, without
save or memory repair. The DS branch used the same ordinary wait. The music
checks read SNES CPU `7E29AE` / core `29AE` or DS CPU `021D09AE` / core `1D09AE`.
They establish request `02`, not audible playback; the DS RAM mirror is separate
from saved slot state.

The final suite passes 3,036 tests with 100% statement and branch coverage.
Ruff, basedpyright and the configured Xenon gate pass. The checks exercise the
software guards; the stopped runtime branches establish the stated route result.

DS automatic world entry is currently limited to USA world `1F1`. Other DS
worlds refuse entry before input, while walking and routes already at their goal
remain available. Unvisited worlds retain conservative ROM predictions, so
lookahead can still miss a live-enabled entrance. Other worlds/builds, original
map `086`, eastern `087`, audible playback, later story and full exact-input
replay remain unverified. See the [runtime runbook](runtime-harness.md#navigation).

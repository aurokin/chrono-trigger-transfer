# Native DS walk level

The navigation driver reads the game's retained walk-level byte rather than
estimating it from terrain and a default level of 1. The native USA ARM9 getter
at `0202A46C..0202A480` resolves the pointer at CPU address `020773B4` and reads
the byte at that base plus `2E155`. Core memory addresses subtract `02000000`.

Both inspected paused sessions resolved the pointer to CPU `021B0000`, with
level byte `01` at CPU `021DE155` (core offset `1DE155`): native DS Cursed Woods
at frame 7011 and converted DS Denadoro Mountains at frame 2909. These are
observations of those sessions, not evidence that the base or level is constant.
The driver resolves the pointer anew for every state read and refuses a short
pointer, an unaligned or out-of-main-RAM base, an out-of-main-RAM target, or a
short level read. It preserves the observed unsigned byte without guessing an
enum or falling back to terrain.

The original USA ROM SHA-256 is
`46df8e729e5f0d67ad382ff208d803efd88154a16b39e820d318bb1a1e7549d5`.
Decoded ARM9 SHA-256 is
`4c5b89f97ef65ff14f0da9b3b27412857f875e8b2f9bd4b29233ce2379dddfb5`.
The ignored local primary review is
`local-data/runtime-probe/native-denadoro-summit-20261008/audit/ds-native-hilt69-recovery-woods-floor-primary-review-v1.json`,
SHA-256 `ae236289652ddd84c6522ed23c0e9fed1e6ba83075814eae23403329f2c6c569`.
The review's eight original instruction spans (1,116 bytes) and eight literals
were independently checked against the decoded original binary. Raw ROMs,
saves and runtime captures remain ignored local data.

Focused tests exercise disagreement between terrain and retained level,
nondefault levels, relocated pointers, changes between successive reads and
refusals before an unsafe dependent read. This change owns no save bytes and
changes no conversion plan. SNES continues to read its native `$0155` byte.

A later [read-only check](../../data/ds_runtime_pointer_live_validation.json)
at native world `1F1 (53,73)`, paused frame2030, uses the updated Python reader
and observes the same CPU base `021B0000` with retained byte `00` at `021DE155`.
Both complete twelve-region captures match the independently recorded reload;
no frames advance or gameplay inputs occur. The reader preserves this unsigned
world value without assigning a terrain meaning. The new Python source and the
session's older runtime metadata revision are bound separately.

A fresh macOS wheel, built through the source distribution, also passes all
86 navigation-driver tests outside the checkout with `PYTHONPATH` absent.
The installed reader's hash matches the source, and the installed CLI starts
there. This qualifies the packaged software; it adds no gameplay or Windows
acceptance.

DS speed, controller latency, coordinate commit, slopes and native actor
collision are separate questions. A one-frame Up probe in the converted
mountain session advanced 2909 to 2910 without moving the leader or changing
the twelve captured save-field groups. Seventeen actor-record bytes changed
without an assigned cause. That result does not prove movement parity,
successful climbing or a need for a particular neutral-frame delay. Other
regions and revisions have not been checked against this getter.

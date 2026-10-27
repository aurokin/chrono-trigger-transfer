# Steam M39A — natural early corpus (partial)

October 27, 2026. **Coverage ends at counter `33`; End of Time `4C` was not
reached. M39 remains open.** [Manifest](../../data/steam_corpus.json) records hashes,
provenance, displayed state, reload evidence, every comparison residual and limits.
Private evidence stays in the main checkout's
`local-data/runtime-probe/pending-20261025/steam-m39a/` and herb's
`~/workspace/ct-m37/m39a-20261026/`. This continued the interrupted new-game run
from live Truce Canyon; no save edits or converted outputs were installed.

**Corpus:** 14 native slot-1 saves at ten counters: opening `03`, pendant-first
fair `08`, Lucca `12`, Frog/Cathedral `15` (before organ, after organ, and dungeon
save point), rescue `1C`, Marle `21`, return `27`, prison `2D`, office `2E`
(before and after native equipment/healing preparation), and future arrival `33`
(before and after Trann preparation). Each frozen world/save-point save was
loaded in a fresh Steam game process and inspected in field/menu. These checks
verify the recorded displayed state, not every payload byte in RAM. Histories
are independent and only partially matched; Cathedral's DS control is a world
save, while the Steam dungeon sample is a field save.

**Paired comparison:** 1,622 unique shared paths per pair: **22,107 matched,
472 player variance, 129 unknown** across 22,708 comparisons. No compared field
was classified DS-only; unvisited exclusive-content families remain unassessed.
Names are NFKC-normalized; other fields use their enumerated integer encoding.
Steam's two repeated-name fields agree with its canonical names. Both DS timer
copies agree at every point. Opaque bytes, field locals, resource upper bytes,
save count and global/container semantics remain unknown. This is bounded
adapter/IR evidence, not whole-save parity.

**Findings:** unrecruited Magus's next-level EXP is **7,940 on Steam versus
9,200 on DS already at `03`**, before any battle. Its cause remains unknown.
Counter `15` also spans distinct organ histories: event byte `FF` is `0` before
the native organ action and `16` afterward, agreeing with DS `post_organ` only
afterward. Same counter and party do not prove matching history.

Both experimental directions ran on all 14 pairs: **15 offline plans and
13 refusals**, with hashes and reasons retained. Steam-to-DS refuses the
Cathedral field/world pair because local transport is unowned. Both directions
refuse `27..33` under the existing story gate. These are expected guards; no
conversion code changed and no planned output received a native acceptance test.

**Native controls:** battles and retries are retained, including defeats in the
600 forest and at Dragon Tank. Yakra and Dragon Tank were ultimately defeated;
Lucca, Frog and Marle transitions were reached. One Site 16 encounter was won.
Native bookmark/resume attempts showed a prolonged black screen and, after a
fresh process, an area-entrance load; selection/bookmark semantics remain
unresolved. These diagnostics are excluded from the corpus and establish no
converter defect. A new DS `future_arrival` control saved and freshly reloaded:
all checked regions match except eight opaque character bytes clearing to zero.
Both raw harness exits remain **2**, with the qualification recorded; both owned
DS sessions stopped and port 55960 is free.

**Cleanup:** every test save and post-test tree is retained locally and on herb.
All 27 prefix-user files, sizes, modes and symlinks match the pre-test backup;
both archives hash `5378581e…ef7ff2f`. Only original `steam_autocloud.vdf` remains,
app userdata is absent, game/input daemon stopped, original Steam PID unchanged,
OFFLINE and Cloud ON. Online sync and haste were not inspected.

T0 exits **0**: ruff, basedpyright, xenon; private pytest **4,305 passed, 5 skipped**;
absent-private **2,998 passed, 1,312 skipped**. Both reach **100% line/branch
coverage**. Manifest hashes/invariants pass. No conversion-code changes or release check.

**Next:** resume from verified `future33-trann-ready`, traverse Site 16 and
Arris/Guardian, recruit Robo and complete Factory, then freeze End of Time `4C`
and magic `4D`. Obtain an exact `4C` DS control or label it unpaired. Earlier DS
pairs still need new per-point fresh reloads if required for M39 closure.
Resolve unknowns and validate consumers before widening experimental gates.

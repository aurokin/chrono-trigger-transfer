# Steam serializer, loader and global state

October 27, 2026. **Research only.** [Field map and evidence](../../data/steam_save_serializer.json)
cover every byte of the version-3 logical slot, with source-structure offsets,
widths, encoding, write addresses and ownership recommendations. Unknown gameplay
meanings remain explicit. Build `11890051`, executable SHA-256 `8fe9d75e…00d7`.
Private tools/disassembly: main checkout's ignored
`local-data/runtime-probe/pending-20261025/swarm-ser/`. No `src/` or tests changed.

**Counters correct the empirical map.** Gold (`R+0B`) and seconds (`R+0F`)
are three bytes each. Their following bytes are independent counters, not resource
bits: clear-save generation (`R+0E`, root `+1A28`) increments/caps at 99 while
producing the post-ending clear save (`6B1D50..81`); ending completion (`R+12`,
root `+1A38`) increments/caps at 99 at ending exit (`6BADBC..D5`). NG+ reset
`4B72F0` preserves both and sets the event/script NG latches. They need not agree.
The former candidate u16 clear count at `R+13` is **two other u8 members**, still
unknown. Ordinary saves do not increment either counter. Preserve both; never
map DS ordinary save count into them. Retain NG+ gates; add native counter
observations and consider nonzero-counter guards for an uncompleted first-cycle policy.

**Common framing is solved.** `common.bin` starts with plaintext u16le version
15, followed by the ordinary encrypted frame (`59D899..8D4`, `59DA75..AA2`). Its
27-byte logical body includes global NG+ unlock at `+2`, last-selected internal
slot at `+3`, options, and a u32be ending-gallery mask at `+17`. Seven retained
native snapshots also round-trip through the executable common codec; selected-slot
values follow native slot changes.
Implement a separate version-15 codec; keep globals/options preserved by default.
Menu modes `2/3` force index 0; `0/4/5` use a volatile index; mode `1` uses
common. Invalid indices also fall back to 0 (`613B22..60`). Normal loading updates
both indices, so preserved common alone does **not** fully explain M38B's observed
default after loading slot 2. Capture the menu mode/callback sequence before assigning
the exact cause or implementing an optional global index write.

**Identity and listing are external.** Filename routine `59B4D0` swaps internal
indices 3 and 20: manual index 3 uses `save_20.bin`; Resume index 20 uses
`save_03.bin`. Other indices format directly. There are 20 manual indices and one
Resume index. Menu population `69E673..6C2` parses slot files independently; missing
or zero metadata timestamps receive a fallback date. No nonzero meta entry is
required by this menu path. Common defaults are initialized on failed reads.
New-slot installation, missing-file controls and special-index UI behavior still
need isolated native confirmation before an importer owns their creation.

**Metadata has a native parsing defect.** `slotInfos` has 21 `savedTime` strings;
saves write `_time64` seconds. The reader calls CRT `atoll` (`622DEA`), so native
`"1,793,050,206"` becomes 1. Retained first/second-slot snapshots show an older
full timestamp becoming `"1"` on the next rewrite. Latest-slot selection compares
these parsed values; tied values retain the earlier index (`69E770..84C`). A future
explicit metadata writer should use plain decimal and preserve untouched strings.
Do not classify this native collapse as converter corruption.

**Storage and repair.** `59BD10` unpacks and `59CAD0` packs the whole slot.
All 44 archives (including the longer X12 names) and 23 native corpus slots
round-trip exactly under isolated x86 execution. Twenty-five synthetic controls
verify version acceptance/refusal, boolean normalization, independent counter bytes
and tail mode `2→0`. Ten names have u8 byte-length prefixes; the writer uses
`strlen`, enabling bounded variable-length UTF-8 support after implementation,
suffix relocation and framing review. Forbid embedded NUL and lengths above 255.
Alignment bytes come from `rand()`; the traced format has no checksum/MAC. Keep
strict bounds checks: native core decoding performs weaker checks than our adapter.
The JSON records boolean, coordinate and live-context repairs separately.

**Limits:** CPU emulation hooks allocation/string assignment; it is not native
loading or gameplay. Option meanings, opaque consumers, full bootstrap and Cloud
remain unverified. No game, Steam, emulator or remote session ran. Native follow-up:
clear/cancel/save/reload/NG+ counter controls; common-index 0/1 comparison; zero/missing
meta listing and grouped/plain timestamps; variable names; internal 3/20 mapping.
T0 results and hashes are in the JSON; no production ownership or milestone closes.

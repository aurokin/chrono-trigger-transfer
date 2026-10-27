# Steam M38D — reverse transport and exact-export recovery

October 26, 2026. **Internal experiment; M38 remains open.**
[Evidence](../../data/steam_m38d_validation.json) records source hashes, differences,
native controls, checks and limits. Private artifacts remain in the main checkout's
`local-data/runtime-probe/pending-20261025/steam-m38d/` and herb's
`~/workspace/ct-m37/m38d-20261026/`. No CLI, browser, registered profile or frozen
release case changes.

`convert_steam_to_ds` plans enumerated DS counterparts of the existing Steam
character, gear, tech, inventory, name, event, loader and location fields, then
validates their coupled representation through the forward planner. It changes
one checksum-valid DS slot and its checksum. Histories, save count, bag flags,
locals and opaque bytes remain the template's. ASCII Steam names become ASCII DS
names; original DS glyph bytes return through the sidecar. Unsupported names,
incoherent player state, exclusive content, NG+ and vehicles refuse output.

**Reverse native check:** M38C's Steam-written Cathedral continuation (counter
`15`) returned onto DS corpus `post_organ`, slot 1. melonDS DS displayed the source
chapter, Crono/Lucca/Frog, gear/effective stats, Potion ×18, Pendant ×1 and 419 G.
The party traversed the open organ passage (`81 → 82`), returned to the world,
saved (count **6 → 7**) and fresh-process reloaded to the same party/menu.
All transported fields match both memory captures. Raw harness boot/reload exit
**2** is retained: the same eight opaque character bytes clear to zero as in the
independent [native Tata controls](native-tata-validation.md). These are reviewed
exceptions, not a raw harness pass. The native save changes 18 bytes: checksum,
count/time, travel/entrance, music history and unowned local/runtime rewrites;
events and player state remain exact. Every owned DS session is stopped.

**Forward scope:** the existing `03..21` gate additionally admits exactly `5D`
and `6C`, with the same first-cycle, no-vehicle and coherence restrictions.
Both loaded, continued, saved and fresh-process reloaded on herb. At `5D`, the
party traversed Denadoro's entrance/waterfall route without repeating Tata's
ambush, then visited Dorino; 4,474 G and player state stayed exact. At `6C`,
Melchior offered repair if the material was found, followed by the shop; opening
and cancelling it bought nothing. The source's 11,182 G and player state stayed
exact. Native saves change 42/30 bytes respectively (travel, time and unowned
runtime rewrites), with all events exact. This grants no continuous range or
general recruit/field/vehicle semantics. The café proprietor hotspot remains
unqualified; reverse mid-game checks are offline only.

**Byte comparison and sidecar:** `post_organ`, `tata5D` and `mel6C` each return
DS → Steam → DS with 76 byte differences: 74 name glyph-width/padding bytes
(logical NFKC names unchanged), plus two checksum bytes. Everything outside the
selected slot stays exact. A real Steam continuation also returns byte-exactly
at the logical-slot level when its original template is retained.
`steam_sidecar` reuses schema-v2 `SidecarDocument` for one private original-slot
snapshot, bound to reversed format/profile/slot identity and the SHA-256 of the
exported logical slot. Restoration emits explicit byte writes into one valid,
same-length slot and refreshes the DS checksum. All three actual DS slots return
exactly; generated tests also restore Steam resource upper bytes and independent
repeated names. **Any changed export, including a native resave, refuses recovery.**
This is exact-export recovery, not a played-return merge. Steam container framing,
meta/common, other slots and global files remain caller-owned; no cipher material
is captured. Snapshot sidecars contain save data and stay ignored.

T0 exits **0**: ruff, basedpyright, xenon; private pytest **4,276 passed, 5 skipped**,
absent-private **2,969 passed, 1,312 skipped**, both **100% line/branch coverage**.
Release check: **1,040 pass, zero fail/unavailable**, `passed` and `complete` true.
These establish checked software behavior; the native evidence has the scope above.

Cleanup restores all 27 prefix-user files, modes and symlinks hash-exactly; both
backup archives hash identically. Only original `steam_autocloud.vdf` remains;
app userdata is absent, game/input daemon stopped, Steam PID unchanged, OFFLINE
and Cloud ON. Online sync and haste were not inspected.

M38 cannot close: played-return preservation, exclusive-content policy, paired T1,
late/NG+/vehicle semantics and broader native field/story consumers remain open.
M39 needs naturally paired Steam/DS checkpoints (opening, Cathedral, End of Time,
`5D`, `6C`, `88`, `BD`, `D6`, NG+), matched parties/history/inputs, save/fresh-load
on both platforms, world and save-point samples, and a classification for every
residual. Keep community/edited stress saves separate. Establish packed vehicle
semantics and a played-value/cycle policy before widening those gates.

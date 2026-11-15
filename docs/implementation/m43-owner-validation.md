# M43 owner saves: initial checks, incomplete

November 15, 2026. **OWNER-1 and OWNER-2 remain open.** No story progression was
played. This record establishes initial load/save/reload behavior and no-play
round trips, not the requested continuous-play pass rule.
[Machine-readable evidence](../../data/m43_owner_validation.json) records exact
changed offsets, hashes, sessions and limitations. Private artifacts are under
`local-data/runtime-probe/audit-20261115/play-owner/` in the main checkout.

Conversions used unchanged commit `8e33727aaea6939a7a8f6455a621fe34f6e33090`, default
campaign/policy and automatic sidecars. Each owner source was converted onto both
the other owner's file and the earliest native template. All four conversions
exited 0 and preserved both unselected slots byte-for-byte.

| Check | SNES owner → DS (both templates) | DS owner → SNES (both templates) |
|---|---|---|
| Initial load | Exact mapped events, primary/secondary location, party, bag, gold, names, techs | All mapped regions exact |
| In-game save/freeze | Accepted at Black Omen save point, D4, DS count cap 99 | Accepted on 600 A.D. world, 15 |
| Fresh-process reload | Events/player identity exact; tertiary-location and eight opaque character differences reported | All mapped regions exact |
| Frozen return onto original source | Exit 0; zero losses; no event changes; other slots exact | Same |

Native controls loaded both original owner sources. The SNES native field load
regenerates the same three tertiary-coordinate bytes as the converted DS load;
its live locals equal both converted DS live locals. Native DS loading zeroes the
same eight character offsets. DS locals initially retained template bytes and
were regenerated on load; subsequent reloads have exact locals. No converter
defect is established by these observations.

All eight no-play returns have exact canonical adapter state. Returning onto the
original DS file is whole-file exact; onto the original SNES file, only frame byte
`0x5E3` (17 → 0) and checksum byte `0x1FF1` differ. Returning onto earliest
SNES/DS templates differs from the original source by 6,189/53,199 whole-file
bytes, respectively. Selected slots differ in 562/27 bytes: 561/25 equal their
return template; remaining bytes are SNES frames/DS checksum. Noncanonical byte
meanings were not individually established. Exact diffs remain in private
`*-return-*.diff.json`; tracked JSON lists selected-slot offsets.

Menu inspection is **partial**. Manually inspected DS owner equipment screens
show the available five characters and their gear/stats. Automated `menus.py`
labels are invalid evidence: a 30-frame opening wait was insufficient, so later
inputs reached the field. All logs/screenshots remain retained. The early DS
save attempt stood outside saving range; a four-frame step upward followed by a
new save succeeded. Neither incident is classified as a converter defect.

Not verified: exhaustive menus/configuration, usable techs in battle, shops/inn,
Epoch/End of Time, revival plus side quest, Cathedral through prison, and native
matched-action story continuations. The scratch `stop-note.md` gives resume
commands. All ten owned session directories report stopped and ports free.
T0 exited 0 with and without private data; no converter code changed.

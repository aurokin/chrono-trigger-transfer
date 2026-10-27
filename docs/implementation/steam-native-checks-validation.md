# Steam integrated native checks — STEAM-CHK

October 27, 2026. **Partial native qualification; no gates widened.** [Fourteen-row
evidence record](../../data/steam_native_checks.json) separates native passes, partial
checks, refusals and missing controls. All 29 input hashes match. Raw evidence remains
in main-checkout `local-data/runtime-probe/pending-20261025/steam-chk/` and herb's
`~/workspace/ct-m37/chk-20261027/`.

The four regenerated M38E returns have identical logical hashes. Each loaded, traversed
a consumer, saved and freshly reloaded: DS Cathedral passage, completed Tata route plus
encounter, Melchior post-Magus dialogue/shop, and Steam Cathedral/manual slot 2. DS
unselected slots stayed exact. Six initial/fresh DS captures have precisely the eight
previously classified opaque character clears; ten other mapped regions are exact. Steam
native rewrites and two unknown selected bytes remain classified.

Both converted `4D` outputs passed post-grant Gaspar talk, Medina gate and arrival/exit
dialogue, natural `4D→4E` world save and fresh reload. Characters/gold stayed exact; all
seven stat records are coherent. Steam spells were inspected. The DS tertiary spawn
rewrite also occurs on the original native DS control. Original Arris attempts in both
directions, and DS field `4E→Steam`, still refuse mismatched locals. Steam world `4E→DS`
won both opening Heckran encounters, saved and freshly reloaded with 425 G/140 Crono EXP
gained and dual mask 5 newly set. **The full Heckran boss/Arris checklist is not
passed.**

Native Load mode 1 with common index **20** selects manual index **0**. The helper
incorrectly accepted 20; its manual bound now ends at 19, with a focused regression for
persisted and volatile indices. Resume's `20→save_03.bin` mapping remains valid. Copied
controls loaded/saved manual 4 (`save_20.bin`) with zero timestamps, and loaded distinct
Resume bytes after starting with metadata missing. Load mode 1/common 3 selects 3; Save
mode 0/volatile 0 selects 0, reproducing the M38B distinction. Native rewriting turns
untouched plain `2000000000` into `2,000,000,000`, and grouped `1,999,999,999` into `1`.
Timestamp tie selection and missing-file/new-slot installation remain unverified.

Tata's native battle advanced Lucca 12→13 and gave reserve Frog/Robo 88 EXP from 118
EXP. All seven saved records remain coherent after reload. Native Padded Vest equip
changed Crono defense 72→50, retained HP 217/217, saved and freshly reloaded; other
characters/gold stayed exact. This qualifies one display/save case; other gear/effects
remain.

| Checks | Native result / remaining requirement |
|---|---|
| 1 | Four returned baselines pass within the stated scope. |
| 2–4 | Bounded results above; full boss/consoles, all gear/effects/growth cases remain. |
| 5 | FD05 condition observed zero; nonzero/setter/handshake controls missing. |
| 6 | 343 identities pass generated checks; opposite-history chest play remains. |
| 7 | Walking consumers pass; natural Epoch/Dactyl controls missing. |
| 8–10 | Late setters, Blackbird and quests lack matched admitted native checkpoints. |
| 11–12 | Arena fixture also has refused `1FB=4F`; early training/extra-area controls missing. |
| 13 | Completed archive is not a before-ending control; diagnostic NG+ candidate still refuses. |
| 14 | Generated lengths 0/127/128/255 and UTF-8/NUL/bounds refusals pass; no growth writer added. |

T0: ruff, basedpyright, xenon; **4,422 passed / 5 skipped** with private data and
**3,115 / 1,312** without, both **100% line/branch coverage**. Release replay:
**1,040/1,040**, passed and complete. Checks validate these contracts; missing native
consumers remain. Late, vehicle, extension, Arena-return and NG+ gates stay closed; no
profiles, global writer or installer were added.

Herb's final 27-file prefix manifest and archive hash match the original
`5378581e…ef7ff2f`; all test saves are retained locally and remotely. Original Steam PID
98468 stayed alive, OFFLINE, Cloud ON. Owned game/input processes and all eleven DS
sessions stopped; no push, tag, publication or deployment occurred. No whole-Steam-RAM
parity, unknown-local semantics, online Cloud sync or haste behavior was verified.

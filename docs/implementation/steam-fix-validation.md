# Steam implementation fixes — STEAM-FIX

October 27, 2026. **Experimental mappings only; NG+ and late counter gates stay
closed.** [Derived evidence and remaining native checks](../../data/steam_fix.json).
No released DS/SNES converter, CLI, browser, installer or release scenario changed.
Private reproducers and all six retained DS sessions live under main-checkout
`local-data/runtime-probe/pending-20261025/steam-fix/`. Herb was untouched.

**B4 was an off-point refusal, not a converter defect.** The original STEAM-ARCH
output (SHA-256 `6e889226…b6062c`) loads at map `188`, `(34,27)` and permits Save.
It saves normally (`96→97`) and fresh-reloads with ten mapped regions exact and
only the eight known opaque character clears. The earlier refusal capture is
at `(21,51)`, event `1CF&80=0`; its native control is at `(34,27)`, latch `80`.
Both ports' script `1FA`, object 15, tests `(34,27)`. Native DS initialization
clears extended bit `80` before scripts; copying that bit cannot repair the
claimed problem. No speculative B4 planner patch was made.

**Ending state now has explicit counterparts.** Steam `R+12` ↔ DS slot `D54`
(u16) transports counts `0..99`; shared extended bit 0 transports the NG+ latch
separately from Steam-only bit `04`. Events `1CF/1FB` retain source state.
A prepared Steam→DS plan accepts slot completion or explicitly supplied decoded
`common.bin` proof and sets file latch `7859` through the existing settings
checksum contract. A separate pure `map_ds_title` preview maps validated DS
file/slot completion proof to `common.bin` logical byte 2, preserving all other
globals; nothing installs that preview. Neither file latch invents a count.
Steam `R+0E` counts clear-data saves and has **no DS ordinary-save counterpart**:
unbound DS exports preserve it; bound played returns restore its captured value
only while ending count is unchanged. Save lineage `D48` remains local.
NG+ directions still refuse; no new-cycle initialization or native acceptance is
claimed. Herb/DS controls must independently exercise ending exit, cancel/accept
clear-data saving, title NG+, equipment/roster/reset behavior, normal save/reload,
a second ending/cycle, both converted continuations and file-global consumers.

**Late field rules are bounded by decoded producers and consumers.** Script `DC`
places Ocean Palace's point at DS `(10,23)` versus Steam `(9,23)`; script `125`
places Lavos's at DS `(11,60)` versus Steam `(11,59)`. Rebase the primary tile and
regenerate C3 local words `9/10` from X, and D6 `7..9` from party IDs and `10/11`
from X/Y. Every other local byte must still match, and an off-point source refuses.
Diagnostic conversions pass both ways; native DS save/reload checks are recorded
in the JSON. After DS play, old archive templates still refuse C3 word `6`
and D6 words `13/255`; their loader/context lifetime needs proof. C6 scratch
word 0 remains unknown. CF consumes roster `7..9`, facing
`26`, party-switch words `20/21/24`, and loader scratch `255`; D4 has word `19`
for party ID 3 but word `7` also feeds a choice/one-shot branch. Those incomplete
rules remain refused. Herb must save/reload C3 and D6 at their Steam tiles and
play each next consumer; C6/CF/D4 need matched-party native captures and proof of
all remaining scratch/scene words before any admission change.

**Arena remains a DS sidecar feature.** Enter through the End of Time's Arena
NPC (DS script `11B`, object 37, `(27,16)`, gate `extended0F&01`; removed
from Steam), acquire a monster,
dispatch training, return to the adventure and make an ordinary DS save. Require
that saved file to contain the actual nonzero monster/training record and fresh-
reload it before exporting. Title/outside-EOT entry is a negative control: the
NPC forbids recordkeeping and the subsequent adventure save can retain zero state.
An active `29B` source, Arena consumables and dummy items still refuse. Generated
offline tests now cover every monster-record byte, masked script bits, live and
expired training, zero timestamps and elapsed-time shifting. They prove storage
restoration, not native monster behavior. Open Arena qualification requires a
persisted admitted first-cycle DS training save, bound export, native Steam play/
save, DS return onto a different monster template, inspection of remaining time
and records, then a normal DS save and fresh reload. Do not bypass unrelated
late/cycle/item/local gates to manufacture that prerequisite.

T0: ruff, types and complexity pass; both full suites have 100% line/branch
coverage (**4,449 passed / 5 skipped** with private data; **3,142 / 1,312**
without it). Release: **1,040/1,040**, passed/complete. Exact counts and input/output
hashes, script spans, loader repairs, commands and cleanup are in the JSON. Missing native checks remain
qualification requirements even when all software checks pass.

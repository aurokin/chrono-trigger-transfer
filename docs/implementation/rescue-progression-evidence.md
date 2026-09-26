# Cathedral Rescue Progression Evidence

The next rescue checkpoint remains research. Independent
[SNES scene evidence](../../data/snes_rescue_scene_evidence.json) and
[DS scene evidence](../../data/ds_rescue_scene_evidence.json) identify matching
script stages, but ROM tracing does not establish successful gameplay transport.
This research adds no profile or production progression writes. The existing
[Cathedral validation](cathedral-checkpoint-validation.md) covers the earlier
recruitment and organ checkpoint only.

As of September 25, 2026 (local time), the current SNES runtime reached
Headquarters and made a normal save in slot 2: map `0x83`, X/Y `(17,41)`, story
counter `0x15`, event byte `0xFF = 0x10`. It has not reached the rescue. This
confirms the Headquarters save point, not a post-rescue checkpoint. A fresh
process loaded the normal save into Headquarters with the same event-buffer
hash, roster and joined mask. Save count 11 and 2,110 gold were observed.
[Intermediate runtime provenance](../../data/rescue_runtime_progress.json) records
hashes, ancestry, the interrupted restart attempt, and remaining limits.

All counters, map IDs, event offsets and masks below are hexadecimal; coordinates
are decimal. Exact ROM hashes, resource hashes, command bytes and interpreter
addresses are recorded in the evidence JSONs.

| Stage | Confirmed script behavior | Transport consequence |
|---|---|---|
| Headquarters puzzle, map `83` | Event `FF` bit `04` opens the onward north door. Bit `02` controls other puzzle tiles; bit `08` can reset on initialization. | Preserve distinct puzzle bits; do not infer completion from the chapter counter. Whether the `02` switch is required on the chosen route remains unresolved. |
| Yakra battle, map `C6` | The postbattle sequence sets event `1ED` to `01`. The SNES consumer identifies it as a keep-current-song latch. | This is not a boss-defeated flag. Winning the battle and completing the Queen interaction are separate stages. |
| Queen interaction | Sets counter `1B` and warps to castle map `78`, X/Y `(31,30)`. | Bind the completed interaction and its location state together. |
| Throne-room departure | Clears event `1ED`, sets counter `1C`, removes Frog from the active party and marks his roster entry inactive. | Counter, full roster and party availability must remain coherent. |
| Marle recovery, map `7A` | Adds Marle, clears event `A1` bit `04`, and sets counter `21`. | This is a later checkpoint with different membership and event state; `1C` and `21` are not interchangeable. |

Both games retain character identity in inactive roster bytes: `80..86` are
valid inactive entries, including within the first three active slots. A vacated
Frog slot can contain `84`, rather than `80`. DS active-member lookup scans all
three slots instead of stopping at an inactive entry. Canonical active membership
must exclude these entries while native roster bytes remain available for
preservation. Inactive membership does not imply that the historical joined bit
should be cleared. The exact final nine-byte roster still requires normal native
saves after the complete departure scene.

A normal world save after counter `1C`, before Marle recovery, is the proposed
next capture point. Its availability and stability remain unverified. Acceptance
requires the following evidence in both formats:

1. Normal native saves before and after the selected transition, with hashes and
   full event, roster/joined, location, inventory, character and tech comparisons.
   Record the actual puzzle route, optional pickups and battle rewards.
2. Independent ownership evidence for every changed persistent bit. SNES chest
   flags and rewards alone do not establish DS equivalents; transferring a bag
   while leaving collected treasure available could duplicate rewards. Bind
   unexplained event and opaque differences instead of masking them away.
3. A bounded conversion plan that rejects unmatched stages or incomplete coupled
   player state and changes only declared bytes plus checksums.
4. Gameplay continuation in each direction: load normally, re-enter relevant
   maps without repeating the rescue, verify party availability, continue to
   Marle recovery, battle, save normally, and reload in a fresh process.

Equal story counters and similar parties are insufficient evidence of equivalent
progression. No whole event-buffer copying or general location transport follows
from these findings.

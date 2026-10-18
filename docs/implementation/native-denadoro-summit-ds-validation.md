# Native DS Denadoro summit validation

The native DS control produced the ordinary broken Masamune award at story
counter `60`, made one ordinary world save, and passed two fresh mapped loads.
This qualifies the native producer and captured persistence. The summit revisit
and paired SNES producer have separate records; the receiving-conversion gate was
retired with the summit return contract on October 17, 2026 (campaign profiles).

The [curated record](../../data/native_denadoro_summit_ds_validation.json)
binds the [prospective protocol](../archive/native-denadoro-summit-plan.md),
independent combined-battle and award/reload reviews, native flag traces,
runtime sources, exact captures, screenshots and journal cutoffs. All payloads
remain under ignored `local-data/runtime-probe/native-denadoro-summit-20261008/`.

| Boundary | Retained observation |
|---|---|
| Native source | `9c54c413…0fc81e`; counter `5D`, save count 29 |
| Combined boss | Actual reward screens and settled field at frame 69614; boss HP alone is not victory or sword-award proof |
| Sword prompt | Frame 72437: “Obtained the broken Masamune!” |
| Award capture | Frame 72561: counter `5D → 60`, ordinary weapon `0050` count `+1`; supplemental 180 key bytes held |
| Settled landing | Frame 73769: live world `1F1 (49,74)`; cached tuple still `(53,63,1)` |
| Normal save | Frame 74467: endpoint `25ea7b4e…24b7d4`, count 30, selected checksum valid |
| Frozen locations | Primary `1F1 (49,74,1)`; secondary `097 (8,0,1)`; tertiary `097 (5,27,4)` |
| DS world copies | `392/592`, corresponding to saved tile `49/74`; saved modes `[5,2,0]` |
| Fresh loads | Two cases, eleven mapped regions each; exactly the original eight character cleanup triples |

The independent combined-battle review covers frame 50524 through true field
69614: 555 exact paired steps, 185 all-eleven-record observations and the
retained resource/reward changes. Native play used 13 Fire, five Wind Slash,
three Ice, eight physical attacks, two Lightning, eight Aura and six Mid-Potion
uses. Each Wind Slash has a separately observed dissipation message. Three
below-100 health pauses required recorded manual healing review; thresholds
were not lowered. Queued effects, animated numbers and raw settled HP are
distinguished, so these counts do not assign exclusive damage to mixed queues.

The award/reload review covers the next 84 paired steps, eight complete
captures, 96 region hashes and 43 screenshot bindings. After the settled
battle, the award holds all seven raw characters, all 44 tech bytes, names,
roster/joined state and gold. The inventory change is an ordinary weapon,
not a key-category grant. The script's cached return tile `(53,63)` is distinct
from the actual landing `(49,74)`; the normal save updates the primary tuple
and world copies. The earlier frame-73529 capture named “world-before-save”
is airborne and is retained without a settled-control claim.

The entire frozen file outside the selected slot is unchanged. Unused slots
retain their existing invalid checksum entries. No checksum repair, RAM/save
patch, savestate, fast-forward or intermediate save was used. Captured overlays
inherit uncaptured timer/count/world bytes and have synthetic invalid checksums;
the actual frozen count, timer, copies and checksum are the full-save evidence.

Both raw boot comparisons initially reported undeclared character differences.
Explicit review checks only the original source-specific triples:
`07:104→0`, `1A:153→0`, `1B:119→0`, `5E:104→0`, `5F:85→0`,
`67:134→0`, `7A:146→0`, `7B:23→0`. An operator mistake read the wrong
character offset and generated an empty first expectation file; it remains
retained. The corrected contract uses slot `045C`, length 672, and was present
before the second process launch. The first corrected review is retrospective.
The second session is a separately launched process with hash-bound input;
its metadata has no parent-session link. Its record ends at boot frame 1960.

The original endpoint audit fails solely because the then-current world-save
predicate requires `2050=00`. Native traces identify that byte as world
coordinate/matcher flags, with explicit native bit-`02` producers and consumers.
The checksum-valid native `[5,2,0]` endpoint and ordinary fresh world loads
support recognizing exact `00/02` in the world-read predicate. They do not
establish a new conversion write rule. Mapped boot regions exclude `2050`,
so they do not supply direct static/working live-byte evidence. A separate
[fresh R3 probe and read-classification fix](ds-world-mode-read-validation.md)
now qualify static `02` and active working `00`; exact attribution of the
original saved-bit producer remains unverified. The original failure is retained.

Rebuild the curated metadata from the matching original checkout with:

```sh
python3 local-data/runtime-probe/native-denadoro-summit-20261008/audit/build-ds-summit-record.py
```

The builder verifies 231 bound artifacts and fixed journal prefixes. It publishes
derived metadata only. The later [native no-repeat revisit](native-denadoro-summit-ds-consumer-validation.md)
and [paired SNES producer](native-denadoro-summit-snes-validation.md) have separate
records. No summit transport admission, converted ancestry, audible playback,
full replay or later campaign acceptance follows from this producer record.

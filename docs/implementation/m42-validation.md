# M42 core correction checkpoint

Status: partial; M42 is not complete. Detail and earlier findings:
[data/m42_validation.json](../../data/m42_validation.json). FIX-CORE-2 extends the
merged FIX-CORE checkpoint, without changing technique or map admission.

The earlier fixes return re-equipped DS-only gear to the bag (or report capacity
loss), replace another template's exclusive inventory on a bound return, reject
nonshared maps in all three tuples, support all eight missing USA keyboard symbols,
and report the actual refusal cause. ROM font/keyboard and clock findings remain
in the JSON. Native DS time caps at 99:59:00, below SNES 99:59:59.

## Reporting and clear count

`owner_ds_s1` → `owner_snes_s1` formerly produced nine history losses, including an
Arena loss without a monster. It now produces one record-keeping loss, listing only
families with bits beyond fresh-game initialization; no Arena or DS-area loss.
Technical region sizes and all captures remain in the report. Each grouped loss
names every required capture; a missing member fails required-sidecar resolution.
SNES → DS unbound notes name the destination records actually inherited. Arena
notes distinguish a monster and training in progress. DS-area progress still has
one combined label: individual Sanctum versus Vortex bytes remain undecoded.

Baselines came from corpus counter-03 slots `fair_pre`, `eu_fair_pre`,
`eu_french03`, `jp_fair_pre`, `jp_kana03`, not zero-filled assumptions. All agree on
area-list, starter-item and Crono Extras bits and Arena `21DB=02`; the independent
Japanese naming control additionally records music `20B3&08`. These initialized
bits are not discoveries. The JSON records values and source hashes.

DS adventure clear count `D54..D55` now travels in history captures and replaces
the destination count exactly on return, including captured zero. It is persistent
lineage state, separate from the file-level title unlock; it is not OR-merged and
is not cleared by the existing cycle guard. Regression tests cover 3 replacing 4
and 0 replacing 4, plus initialization suppression and grouped capture coverage.

## Native technique control and remaining gaps

Enhasa final-battle slot 1 loaded natively on SNES. The technique menu showed only
a dimmed Kiss for Ayla. A normal save retained every technique byte, including
count 8/mask 00; fresh reload passed all ten identity regions. Frozen save SHA-256:
`895b1400a9b4eb6ae1a80e254d43dea59bbcee8efe51b38b1c2251535aa7e9bc`.
The first attempt loaded the wrong slot; retained, stopped, excluded from evidence.
This establishes native tolerance and persistence, not native producibility.
Admission remains strict pending completion of the requested static audit.

GameFAQs 18311 loaded its exact technique bytes and opened the native tech menu;
Frog's menu was not successfully inspected. The save helper failed to freeze at
the already capped save count 99. No fresh-reload qualification is claimed.
All owned emulator sessions are stopped; ports 56040/56041 are free.

Still open: finish count/mask menu, battle, learning, NG+/magic-gate writer tracing
and admission decisions; native validity of malformed GameFAQs 18394 inventories;
secondary/tertiary location consumers and stale-map safety; exact Sanctum/Vortex
labels; Arena `2137&02` producer/meaning; DS-only bag-order reproduction/restoration.
PLAY-DSONLY's report and inside-Arena/Vortex saves exist, but no post-exit samples
were available in that report and no new all-slot DS-progress census was run.
Empty legacy sidecars require no new rule: without entries or story they supply no
restorable lineage evidence; modern story-bearing sidecars already bind empty sets.

Validation and exact test counts are recorded in the JSON. No frozen release cases
changed. No new converted-output gameplay has been qualified in this checkpoint.

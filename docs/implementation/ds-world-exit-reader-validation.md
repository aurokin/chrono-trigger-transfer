# DS world-exit production reader validation

On 2026-10-08, the isolated reader extension passed fresh native DS entry and
ordinary-return checks for USA worlds `1F0` and `1F2`. The actual imported
production reader was
`src/saveconv/games/chrono_trigger/navigation/world_live.py`, SHA-256
`d90fe26159f6947be6b7c655950383c51a0125f5d19928cdb908747c265f4553`.
It remained unchanged throughout both sessions. Main source was unchanged.

The qualified extension was subsequently integrated in main commit `21a1eed`.
Combined checks with the world-flag read fix passed 3173 tests with zero skips,
full statement/branch coverage, Ruff, basedpyright and Xenon. The original
runtime evidence still refers to its isolated captured revision and hashes.

The curated record is
[data/ds_world_exit_reader_runtime_validation.json](../../data/ds_world_exit_reader_runtime_validation.json).
It binds the pre-input protocol, helpers and amendments, actual imports,
original sources, creation metadata, configurations, logs, input journals,
raw capture-region hashes, snapshots, images, comparisons and stops. The
ignored artifact ledger contains 168 SHA-256 bindings. Raw saves, ROMs,
RAM tables and captures remain under ignored
`local-data/runtime-probe/world-exit-reader-validation-20261008/`.

## Reader contract

The reader validates each world's exact native identity, including records
that cannot become navigation graph edges. Only bit `0x80` in the first record
byte may differ from the reference identity. Paused double captures, stable
current world, pointer/span checks, all aliases, full native count, stride
and matcher checks remain required.

| World | Public records | Native records | Identity-only records |
| --- | ---: | ---: | --- |
| `1F0` | 80 | 81 | Script record 0 and extra record 80 |
| `1F1` | 74 | 75 | Extra record 74; existing qualification retained |
| `1F2` | 20 | 24 | Extra records 20–23 |

`1F0` record 0 uses the native script identity and always exposes
`enabled=False`, even when its native enable bit is set. Native extras remain
outside the public tuple; a well-formed native-extra matcher can be read but
has no admitted graph index. Worlds `1F3`–`1F7` remain unsupported for this
automatic DS reader. Shared-reference counts and native counts fail closed.

## Fresh sessions

Both original sources passed selected-slot checksum and world-save predicates.
Each boot reached frame 1960 and matched all eleven mapped regions plus 180
key bytes, except the eight source-valued character cleanup triples declared
before loading. The raw harness report classified those differences as
unexpected (`passed=False`); the separate exact-triplet review passed before
travel. No additional mask or exception was introduced.

| Branch | Original source SHA-256 | Entry guard | Settled field | Ordinary return |
| --- | --- | --- | --- | --- |
| `ds-reader-1f0-01`, port 55414 | `84ad99ed56ddf92a1f1d01f29abe6258cd4945e7485e93ea5d7818435cbb622c` | Frame 2490, index 26, matcher 208, enabled | `024` at `(12,10.996)`, clear image/capture 2677 | `1F0` `(116,47)`, frame 2767 |
| `ds-reader-1f2-01`, port 55415 | `5d5b15c484ec3299ffaa3584667760a151d07869df2e651980e19991b374e3d1` | Frame 1993, index 2, matcher 16, enabled | `0D0` at `(8,11.996)`, clear image/capture 2124 | `1F2` `(27,55)`, frame 2210 |

Every post-boot A was immediately preceded, under the owned session lock, by
an actual production reader snapshot confirming its enabled index and exact
`8*i` matcher. No intervening input occurred. Boot and final world snapshots
validated 81/24 native records and exposed 80/20 public flags. The native table
hashes were respectively
`d9159a36c70a199541bcda1a9282023312724784509b37fce27b08d37fc5fa0f`
and `0f0d404df6510449c7889c7c6e1a0852246c5c052c8032ac401d925f1b46804b`.

The `1F2` explicit point-navigation diagnostic to `(26,54)` returned
`unreachable` without input. `route 0D0 --dry-run` planned shared exit 2 without
input. This distinguishes the point model from the rectangle/parity route
plan; an automatic route was not executed. The actual run used the declared
ordinary `up:8` from observed `(27,55)` to `(27,54)`, then the guarded A.

## Byte and process review

Direct raw 512-byte events, all 44 tech bytes, 180 key bytes, 672 character
bytes covering all seven characters, 112 name bytes, 1388 inventory bytes,
10 roster/joined bytes and four gold bytes held across retained boot, settled
field and final world captures. Six projected player groups also held.
Changed captured bytes were limited to locations and locals. These were
unsaved partial projections: uncaptured input timer, count and world-copy
values remained input values, and projection checksums were invalid. This
provides no whole-save, elapsed-time or serializer/persistence claim.

The stopped journals contained 105 and 53 completed step pairs, with matching
start/completion tokens, masks and contiguous frame spans; no unmatched
starts remained. Both owned process/caffeinate pairs exited, ports were free,
control failure lists were empty and source/input/working hashes held. No
save, item use, rest, battle or quest progression occurred in these branches.

Two constructed controller metadata errors occurred at `1F0` frame 1960:
a session-name lookup, then a missing reporting key after a successful reader
capture. Both attempts were retained and amended before travel. Neither
sent input, retried boot or changed the shipping reader. The first `024`
image at frame 2617 was black during transition and is excluded as visual
acceptance; ordinary `none:60` yielded the independently viewed clear image
at 2677. The `0D0` image at 2124 was also independently viewed.

## Checks and limits

Worktree checks passed: 2940 tests, 208 optional local-data skips, 100% statement
and branch coverage (10956 statements, 3242 branches), full Ruff, basedpyright
and Xenon. The reader itself covered 109 statements and 36 branches. Tests
exercise the new world contracts, native-only identities and exclusions,
all destination bytes, count/matcher failures, alias guards and paused
mutation failures. The first check omitted optional ignored historical payload tests. A later
isolated full-suite check used 230 individual-file references to the existing
fixtures and passed all 3148 tests with zero skips and the same full coverage.
All 208 initially skipped tests ran; fixture hashes and the 168 runtime ledger
bindings held. The separate check record is bound in the curated JSON.

This evidence covers two selected native entrances and returns. Native-only
records were validated but never entered. Fresh `1F1`, other entrances,
audio, full input replay, normal-save persistence, converted story behavior
and later progression were not verified by this protocol.

# October 9 outage recovery handoff

All four active RetroArch sessions ended during the reported power outage.
Root checked the recorded processes, ports and global RetroArch/caffeinate
inventory at 17:02–17:03 UTC: none remained. No restart or input was sent during
that audit. Main was clean at `44073030bd021505a03f739fe396b2ca76610ec9`.
The ignored root record is `audit/root-power-outage-recovery-v1.json` under the
experiment root, SHA-256
`42727f43c3db6db377d012a7b6c5676c03ca25730e916bee6ae679d948550805`.

The original source, session `input.save` and working game-save files are exact
for every interrupted session. No normal in-game save or emulator state contains
their unsaved progress. Preserve each old directory and journal. Fresh recovery
must use new sessions and independent observations; never relaunch an old
session and interpret frame zero as a continuation.

## Immutable recovery inputs

All paths below are under ignored
`local-data/runtime-probe/native-denadoro-summit-20261008/`, except the two
converted inputs under `local-data/runtime-probe/tata-transport-20261008/`.

| Interrupted session | Source SHA-256 | Last recorded boundary |
| --- | --- | --- |
| `ds-summit-A-play-01`, port 55403 | `a8163a40b79b0fc80f7479541f88ba5a7149102602caa5e5a2b26384132f1033` | Combined battle, frame 65407; boss 2051/3600; one physical attack pending |
| `snes-summit-B-play-01`, port 55402 | `e64a1ab5885bbfdc525dba274ef0b4496055f1564fcb9ca855ed9a6bf3daacb6` | Frame 13604; `092` target 9 at 102/146 HP; all party `1E=10`, strict guard stopped |
| `ds-native-hilt69-01`, port 55415 | `e1bd519bae554543b63dee972b01304e58354cc7e17e94b56833b4db61a3fd96` | Frame 3270, world `(31,95)`, matcher `FFFF`; no entrance A |
| `snes-native-hilt69-01`, port 55416 | `966c28618022c8f6b5649c9e878651f4caee054cd62aec5935d46dd359660aa5` | Strict ten-region fresh boot, frame 604, before all preparation inputs |

Converted input paths are `ds-Areturn-firstload-01/frozen/immediate.sav` and
`snes-Breturn-firstload-01/frozen/immediate.srm`. Native inputs are
`ds-native-hero66-01/frozen/native-hero66-world.sav` and
`snes-native-hero66-01/frozen/native-hero66-world-01.srm`.

The native Medal sources have selected count 31 and counter `66`, Medal one and
Bent Sword one. Their unselected native slots have retained invalid checksums;
they are original native sources, not automatically valid conversion templates.
No source checksum repair, field-memory synthesis or new exception is authorized
by these observations.

## Integrated work

After verifying every emulator had ended, root integrated:

- `3337f64` and `009a653`: separate strict sidecar-backed summit return, including
  supported DS wrapper identities; actual converted acceptance still pending.
- `2f2b18c`: reject missing, invalid or empty release-manifest inventories before
  writing a summary. Missing local payloads remain unavailable evidence.
- `bc14d06`: curated native SNES completed-summit consumer evidence, including
  deviations and qualifications.

Main equivalents are `1f25f69`, `558fb5f`, `75d070b` and `7e235a2`.
Integrated checks passed: 3,357 tests, zero skips, full statement/branch coverage,
lint/type/complexity and a zero-finding Diffwarden review. Local archive checks
passed all 66 manifests and 1,028 cases; independent gameplay release acceptance
remains open.
Historical sessions/helpers remain bound to original clean `4407303`; their
metadata must not be rewritten to match the integrated revision. New sessions
require new reviewed revision/source/config bindings.

## Next actions

1. Finish the retained-artifact outage audits and the integrated software checks.
2. Confirm SNES recurring-HP-loss semantics from the native routines and qualify
   a visible recovery action. Preserve the status refusal; do not weaken it.
3. Confirm the forest entrance's native cover predicate. A geometric rectangle
   match alone failed at `(31,95)`; require the actual selected matcher before A.
4. Freshly load both native Medal sources and replay only qualified preparation
   and world movement, stopping at entry/new battle/producer boundaries.
5. Replay the actual converted ascents from their original Tata saves, obtaining
   ordinary summit saves and fresh reloads before either summit return.
6. Validate both summit return orders and receivers, then implement and validate
   separate Medal/Hilt transport families. Later campaign and independent release
   gates remain in [the completion ledger](../project-completion.md).

Gameplay, original map `086`, audio, later story, full exact replay and whole
campaign acceptance remain separate. A software check does not close them.

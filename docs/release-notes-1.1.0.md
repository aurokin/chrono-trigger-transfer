# 1.1.0

Released October 28, 2026 (tag `v1.1.0`). The wheel and source archive are attached to
the GitHub release; no package index upload. [Changelog](../CHANGELOG.md) ·
[Release audit](implementation/rc-audit-1.1.0-validation.md)

## Scope

1.1.0 adds bounded **CLI-only** `ds-to-steam` and `steam-to-ds` conversion to the
SNES ↔ DS capabilities in [1.0.0](release-notes-1.0.0.md). The browser remains
SNES/DS-only. Python 3.13+ is required; the wheel has no runtime dependencies.
Each command uses populated source and template slots, creates a fresh output,
and preserves unselected slots and unowned bytes. Steam folder outputs also copy
meta/common, Resume and other files unchanged. Default/Continue selection is
unchanged; load the selected manual slot explicitly. Manual slot 4 maps to
`save_20.bin`; `save_03.bin` is Resume and cannot be selected.

Every Steam conversion, including a dry run or return, requires the user's own
`Chrono Trigger.exe`, Steam build **11890051**, SHA-256
`8fe9d75e4cdc279645c5bc932fc163fd67147255fc0c673ac45bbf0a6d2e00d7`.
Unknown or updated executables refuse. Cipher material is derived in memory;
no executable, save, ROM, game-file content or cipher key ships. Declared game
and emulator identities are in [declared versions](../data/declared_versions.json).

The admitted boundary is first-cycle `03–21` and sampled
`27/2D/2E/33/34/37/3C/4C/4D/4E/5D/6C`, worlds `5D–C2`, `C4–CE`, `D0–D6`,
the qualified Ocean Palace `C3` save point, and the idle Blackbird `CF` cell at
(21,10) with live confiscation. Bounded New Game+ startup/continuation and saved
Arena training are admitted. Story, cycle, local-state and vehicle gates apply
to both original saves; source save-kind, names, roster, stats and items must
also pass. A listed counter alone does not qualify a save or every route.
Printable ASCII names must fit the existing individual Steam UTF-8 byte lengths
and the six-character mapping. Other field locals, unsupported vehicles/cycles,
active Arena locations, dummy/unmapped items and unrepresentable state refuse.
The [operator guide](implementation/operator-guide.md#steam-cli) defines usage.

Restoration sidecars are bound to the platform pair and exported state. Arena
consumables are omitted with individual reported losses and restored under the
bound-return rules while ordinary gains survive. After exact snapshot recovery,
the next sidecar is exact-only when a played baseline cannot be reproduced.
Keep each sidecar beside its output or pass it explicitly after moving the save.
An automatically discovered SNES/DS sidecar is ignored with a warning on the
Steam hop; an explicit wrong-pair sidecar refuses. Persistent experimental IDs
are retained for report/sidecar compatibility.

SNES ↔ Steam uses **two conversions through a real DS template**, with each hop's
sidecar retained. There is no direct command, fabricated template, or promise to
restore every loss across all three platforms. Outputs and reports inside a
recognizable Steam save root refuse. The CLI does not install saves or manage
Cloud; work from backups outside the live folder with the game closed.

## Evidence and changes since 1.0.0

[CLI](implementation/steam-cli-validation.md),
[independent review](implementation/steam-review-validation.md),
[world](implementation/steam-world-validation.md) and
[late continuation](implementation/steam-late2-validation.md) records establish
bounded ownership, refusals, exact and played returns and native consumers.
The world/late records supersede the older gate matrix's closed world/CF ranges.
Offline Linux/Proton runs explicitly load selected slots, play converted saves,
make ordinary saves and reload them in fresh processes. They include Last Village,
Death Peak's first helper and bounded Blackbird equipment recovery in both directions.

The [installed E2E run](implementation/steam-e2e-validation.md) found a played
Arena next-sidecar failure and first-hop sidecar discovery failure. The
[fix and fresh native follow-up](implementation/steam-e2e-fix-validation.md)
resolve both; Arena returns retain the monster and consumables, the unchanged-path
SNES hop saves natively, and an admitted completed-source New Game+ reaches a
world save and fresh reload. The original incompatible native DS completion
sample still refuses; no admission override counts as evidence. The
[cleanup replay](implementation/cleanup4-validation.md) preserves recorded outputs.
The DeSmuME truncated-payload, Windows test and browser QA fixes preceded
`v1.0.0`; they are retained, not new 1.1.0 changes.

The [1.1.0 audit](implementation/rc-audit-1.1.0-validation.md) records isolated
wheel installation, real pinned-executable conversions, artifact inspection and
T0. The frozen release checker covers **1,040 SNES/DS cases**; its completeness
is limited to that catalog and does not qualify Steam. Steam rests on its
separate offline/native evidence.

## Known limits

- **Online Steam Cloud reconciliation and native Windows/Steam Deck import are
  unverified.** Native Steam evidence is Linux/Proton, offline with Cloud enabled;
  platform instructions are guidance, not acceptance evidence. M40 remains open.
- No every-counter/every-route gameplay qualification, whole-payload Steam RAM
  parity, broad field-local support, or arbitrary vehicle transitions. Blackbird
  evidence covers one recovery chest per direction, not full escape.
- The fresh Arena follow-up does not enter a new Arena UI/battle or save/reload the
  final Steam return. The fresh SNES-hop Steam save was not freshly reloaded.
- The SNES/DS M18 full routes still lack identical-input native replay. Existing
  reported loss/clamp, DS-only-state and version-selection rules remain.
- Browser physical devices, the Safari app and spoken screen-reader output remain
  untested. The browser page was redeployed with the 1.1.0 package; its features are
  unchanged (SNES/DS only).
- CI on the release candidate passed on Linux, macOS and Windows (run 40722714690,
  `7b2969f`); later commits change only docs and plans.

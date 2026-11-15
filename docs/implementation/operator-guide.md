# Operator Guide

Convert one selected save slot in either direction. The default campaign profiles
carry the source's story, location, party and player state into an existing
destination save. The `*.default` profiles keep the destination's story instead.

## Supported versions

Validated: **Chrono Trigger (USA/Japan)** for SNES/Super Famicom and **Chrono Trigger (USA/Europe) (En,Fr)**
and **Chrono Trigger (Japan) (En,Ja)** for DS, with hashes in
[declared versions](../../data/declared_versions.json).
Other regions, re-releases, revisions and ROM hacks are unverified.
The 1.1.0 release adds bounded Steam CLI commands using build **11890051** and
the owner's executable; see [Steam below](#steam-cli). Steam is unavailable in
the browser.

A `Version check:` warning names the selected source or destination slot and the
name fields that look different: bytes outside the selected SNES name table, invalid
DS name codes. The CLI prints it on stderr and puts it in the JSON report's `warnings`; the browser shows it in the summary. It is
an encoding clue, not a region identification. The CLI refuses an explicit SNES
source encoding when all names read only with the other choice. DS → SNES also
refuses when the destination SNES names cannot be
read in the chosen `--snes-version`, because names written with the wrong version
display as unrelated letters in the game. The refusal names the other version when
all eight names read correctly there. Unsupported custom names or edited data can also trigger it. Native French
accent codes, six-letter USA/EU defaults and Japanese kana/kanji names decode
without a version warning. Check which game produced both inputs before proceeding.
Names,
language choices and shared container markers cannot reliably identify region;
a run without warnings does not establish compatibility with a declared version.

A refused real write can exit before creating `--json-report`; read stderr for
the reason. Use `--dry-run --json-report PATH` to retain a plan/report for this
destination-name refusal.

Japanese names that USA SNES cannot represent keep the SNES template's name and
produce a reported loss; the restoration file returns the exact DS name, without
transliteration. JP DS saves store language in the adventure slot (`0x2208`) as
well as settings (`+0x2C`). Conversion preserves the DS template's language; set
it in game before making the template. JP native name entry has five positions.
See [Japanese DS validation](japanese-ds-validation.md).

<a id="steam-cli"></a>
## Steam CLI

Install the 1.1.0 release as described in the README, or prefix commands with
`uv run`. Steam needs `--steam-exe PATH` on **every** conversion, including dry
runs and returns. Only `Chrono Trigger.exe` SHA-256
`8fe9d75e4cdc279645c5bc932fc163fd67147255fc0c673ac45bbf0a6d2e00d7`
(build 11890051) is admitted. Unknown/updated executables are refused; cipher
material stays in memory. No executable or key ships with the package.

These commands retain the bounded planners' gates: first-cycle counters
`03–21`, plus sampled `27/2D/2E/33/34/37/3C/4C/4D/4E/5D/6C`, world-map counters
`5D–C2`, `C4–CE`, `D0–D6`, the Ocean Palace `C3` point and the idle Blackbird
cell `CF` point with live confiscation. Bounded NG+ startup/continuation and saved
Arena training are admitted. For ordinary conversions, story, cycle, port-state
and vehicle gates apply to both original inputs; field-local compatibility also
depends on the template. Exact snapshot recovery follows the sidecar policy below.
Transported names, equipment/stats, inventory and roster must pass their source
checks. Arena consumables are omitted with reported losses and kept in the return
sidecar. Other field checkpoints, active Arena and unsupported vehicles remain closed.
A counter in the list alone does not promise admission or native qualification.
Do not bypass a refusal by editing its counter or flags. Names must map through
admitted printable ASCII and match each existing Steam name's UTF-8 byte length.
Broader glyph/variable-length support is not enabled. See
[CLI validation](steam-cli-validation.md) and the detailed linked native evidence.
The [world](steam-world-validation.md) and [late-scope](steam-late2-validation.md)
records supersede the earlier gate matrix's closed world/Blackbird ranges.

Work with backed-up saves outside the live Steam folder. These examples first
write only a report:

```sh
ct-convert ds-to-steam \
  --ds source.sav --ds-slot 1 \
  --steam-template steam-folder-backup --steam-slot 2 \
  --steam-exe "/path/to/Chrono Trigger.exe" \
  --dry-run --json-report forward.report.json

ct-convert steam-to-ds \
  --steam steam-folder-backup --steam-slot 2 \
  --ds-template my-ds-save.sav --ds-slot 1 \
  --steam-exe "/path/to/Chrono Trigger.exe" \
  --dry-run --json-report reverse.report.json
```

Replace `--dry-run` with `--out new-steam-folder` or `--out continued.sav` and
choose a fresh report path. DS slots are 1–3; DS input is raw `.sav`, while a
reverse DS template may be `.sav` or valid `.dsv` (its wrapper is preserved).
Steam slots are **manual slots 1–20 as shown in-game**. Slots 1/2 use
`save_00.bin`/`save_01.bin`; slot 4 uses **`save_20.bin`**; remaining manual slots
use their zero-based index. **`save_03.bin` is Resume**, excluded from the CLI.
The special filename mapping has code and manual-4 native evidence; the documented
import recipe uses natively established slots 1/2.

A Steam argument may name a folder or the selected `save_NN.bin`; a filename
must agree with `--steam-slot`. A folder template produces a **new folder** with
only the selected encrypted slot changed. It must be flat, contain existing
`meta.bin`/`common.bin`, and have no links or subdirectories. All companions,
Resume, markers and other slots are copied byte-for-byte. A file template
produces one new encrypted file; install it only as the selected `save_NN.bin`.
Outputs, reports and sidecars must be fresh, outside all input/output trees;
no in-place write or new-slot installer is provided. Refusals exit 2. Planner,
sidecar and executable refusals are included in a requested JSON report; early
path/read/structure or write failures may have stderr only.
The CLI also refuses writes inside any ancestor folder containing both `meta.bin`
and `common.bin`, including in single-file mode. This conservative guard cannot
identify every possible live save root; keep all work outside the live folder.
When a dry run includes `--out`, it checks the prospective sidecar path too.

`meta.bin`/`common.bin` are never edited. This preserves dates, global unlocks,
options and last-selected index; Continue/default selection can still point to
another slot. Always choose the imported slot explicitly through **Load** and
recheck the selected slot in the Save dialog. No global NG+ installer is enabled.

By default every successful export captures a guarded return sidecar:
`<out>.saveconv.sidecar.json`, **beside** a folder output rather than inside it.
It contains private slot snapshots; keep it outside Cloud's save root along with
reports and backups. `--sidecar-in PATH` supplies it explicitly after a copy or
rename; otherwise discovery uses the source file/folder path. `--sidecar off`
reads/writes no sidecar and cannot be combined with `--sidecar-in`.
`required` captures the same complete snapshots and refuses an unusable input.
Steam sidecars refuse malformed or unbound DS/Steam inputs even when discovered.
An automatically discovered sidecar for a different platform pair is ignored
with a warning and a report note; an explicit wrong-pair `--sidecar-in` refuses.
Changed exports use the existing bounded played-value policy for names,
DS history/Arena storage and Steam port
flags; shared progress comes from the played source. Unchanged exports restore
the original selected slot exactly. An exact recovery emits an **exact-only**
sidecar for the next hop, with an explicit warning; it cannot restore after further
play. This avoids claiming a played baseline that the existing API cannot reproduce.
Bounded native Arena-return evidence is in the [gate record](steam-gates-validation.md);
[installed CLI rechecks](steam-e2e-fix-validation.md) cover a played return and its next hop.
Three-platform travel uses a real DS save as the intermediate template, with
separate sidecars for each hop.
For SNES → DS → Steam, pass the intermediate DS save at its original path; the
Steam command ignores its adjacent SNES/DS sidecar and writes its own DS/Steam
sidecar. Retain both. Never pass the first hop's sidecar explicitly to the Steam
hop. There is no direct SNES/Steam command or three-platform loss-restoration guarantee.

### Locate and import on Windows, Linux or Steam Deck

The [Cloud/import research](../research/steam-cloud-import.md) distinguishes
established offline behavior from proposed precautions and unverified online
reconciliation. The CLI creates reviewable files and does not control Steam,
Cloud, metadata or installation.

1. Close Chrono Trigger on every device. Back up and hash the **whole** local save
   folder somewhere outside it. On Windows, find the actual Documents known
   folder (it may be redirected):
   `Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\Chrono Trigger'`.
   On Linux/Deck, use the active Steam library's
   `steamapps/compatdata/613830/pfx/drive_c/users/steamuser/Documents/My Games/Chrono Trigger/`,
   including any custom library/compatdata path. Inspect it in Desktop Mode on
   Deck; the host's `~/Documents` is not the Proton location. Windows/Deck device
   acceptance has not been established by this CLI work.
2. For the normal online-client procedure, with the game closed, disable per-game
   Cloud under Properties → General and verify OFF; Offline Mode alone only delays
   later sync. Exit Steam before replacing files. Preserve app-613830 userdata/cache
   separately if present;
   `userdata/<steam-account-id>/613830/remote` is **not** the installation target.
3. Choose an already populated manual slot 1 or 2. If needed, create and fresh-load
   it in-game with Cloud OFF, exit, then back up that complete folder. Convert
   against this backup. Review the dry-run report and the real output's hash.
4. Replace **only** the selected `save_00.bin` or `save_01.bin` in the actual save
   folder and verify its installed hash. Keep existing meta/common, other slots,
   Resume and account marker. No metadata timestamp edit is required for the
   established existing-slot imports. Keep all backups/reports/sidecars outside
   the folder: its top-level `*.bin` files are eligible for Cloud synchronization,
   including stray `.bin` backups.
5. Start Steam with per-game Cloud still OFF. Explicitly Load the imported manual
   slot. Check party, location, resources and equipment, play a relevant consumer,
   save to that same slot, exit, and fresh-load. Freeze and hash the accepted whole
   folder separately. Native saves may update meta/common/Resume. Offline Proton
   imports have sampled evidence; each new conversion still needs this acceptance.
6. Leave Cloud OFF until any online promotion is intentionally authorized and
   backed up. Re-enabling may reconcile immediately; timestamps do not guarantee
   precedence. If a conflict cannot clearly identify the verified local set,
   cancel it. Do not delete caches or touch timestamps to force upload. Confirm
   successful app-613830 sync and remote downloaded hashes before opening another
   device; otherwise promotion remains unconfirmed. First reconnect, conflict
   handling and Windows ↔ Proton/Deck sync remain unverified.

For a client that is **already in Offline Mode**, the recorded herb procedure
keeps Steam running and per-game Cloud ON: close only Chrono Trigger, back up and
hash the complete actual save folder and app-613830 userdata/cache, convert
outside that folder, then replace only the selected populated manual slot as in
step 4. Explicitly Load, play, save and fresh-load by restarting only the game;
freeze the accepted folder. Keep the client offline throughout. For offline
recovery, close only the game, retain the failed folder/logs, and restore the
complete backup and any separately captured userdata/cache while Steam stays
offline. This procedure does not verify later online reconciliation; reconnecting
or re-enabling sync remains a separate, unverified promotion step. Neither
procedure establishes native Windows or Deck acceptance.

For recovery with the normal online-client procedure, close the game, disable
Cloud and exit Steam. Retain the failed folder/logs externally, restore the
**complete** chosen backup with its companion
files, and fresh-load with Cloud OFF. Do not merge conflicting meta/common files
or restore a stale cache as a sync command. Recover from your external backup if
sync already replaced a file; server-history recovery is unverified.

## Choosing the SNES version

Use `--snes-version usa` for USA SNES and `--snes-version japan` for retail
Japanese Super Famicom, in either direction. It chooses the SNES source decoder
or destination encoder. When exactly one codec reads all names, the CLI selects
and announces it on omission. An explicit incompatible choice names the other
`--snes-version` as the fix. Otherwise USA remains the fallback; this is a name
encoding clue, not automatic region identification. The two ROMs share their slot layout,
checksum and file markers, and many name bytes are valid in both codecs with
different meanings. Explicit selection does not authenticate a ROM or hack.

For Japanese SFC → Japanese DS, also choose `--ds-version japan` to transfer
kana/kanji names that both games can hold. The destination slot's Japanese
language setting selects the Japanese name policy when the flag is omitted.
English and French settings do not identify a region; USA and Europe share the
same policy. Only incoming kana requires an explicit choice when the destination
is ambiguous. Non-ASCII Japanese names going to
USA/EU DS retain the destination spelling, report each loss and capture the
original for an exact return. Shared blank/digit/punctuation names transfer.
USA/EU DS Latin names going to Japanese SFC retain the destination where the
kana codec cannot represent them; the DS originals return through the sidecar.
All supported return-trip rules still keep played names when the player renames
them. No transliteration or silent truncation is applied.

Japanese SFC names have five glyph positions in six bytes: kana, voiced and
semi-voiced forms, digits, punctuation and the default `魔王`. The DS template
continues to own language. See [M36 validation](japanese-sfc-validation.md).
The Python browser API exposes `SelectedFile.version` for the SNES file and
DS destination (`usa`, `europe`, `japan`), and `inspect(..., snesVersion="japan")`.
The browser's per-file controls supply these choices for inspection and
conversion. An unreadable SNES destination offers a one-click version switch
when the alternate codec reads every name; this is a text clue, not region proof.

## Install and find the common path

Requires Python 3.13+. Install a provided or locally built wheel in a virtual
environment using the [README quickstart](../../README.md#install), then run
`ct-convert --version`. Commands in this guide use that installed CLI. From a
development checkout, run `uv sync` and prefix `ct-convert` with `uv run`;
use `uv run python` for the Python examples. A wheel needs neither a ROM nor a
local fixture catalog for explicit-template conversion.

For a first conversion:

1. Save on the world map or a save point; close the emulator and keep originals.
2. Choose populated, checksum-valid source and destination slots, numbered 1–3.
3. Preview the direction below, inspect the report, then write to a new path.
4. Keep any `.saveconv.sidecar.json` with the output for the return trip.
5. Load the selected output slot, check the chapter, location, party, equipment,
   inventory and relevant story interactions, then save normally and reload.

### Contents

Common path:

- [Continue a playthrough](#continue-a-playthrough-on-the-other-platform)
- [Preview and write](#preview-and-write)
- [DS wrappers and a .dsv return](#ds-wrapper-options)
- [Reverse conversion details](#reverse-ds--snes-details)
- [Restoration sidecars](#restoration-sidecars)
- [Output protection and recovery](#output-file-protection)
- [Current fidelity boundary](#current-fidelity-boundary)
- [Read the report](#report-shape)

Optional workflows and bounded profiles:

- [Optional title New Game+ unlock](#optional-title-new-game-unlock)
- [Source-exact inventory](#source-exact-ordinary-inventory-profiles)
- [Catalog-assisted conversion](#catalog-assisted-forward-workflow),
  [ranking](#rank-curated-ds-templates) and [catalog validation](#validate-the-curated-template-catalog)
- [Batch previews](#batch-auto-migration-dry-runs)
- [Cathedral](#opt-in-cathedral-checkpoint-profiles),
  [rescue](#experimental-rescue-checkpoint),
  [cat/candy](#experimental-cat-and-candy-history),
  [Silver Points](#experimental-silver-points) and [household](#experimental-household)

Research and development (after the operating instructions):

- [Story-report internals](#story-transport-report-stage-0)
- [Retired story profiles](#retired-story-history-and-crossing-profiles)
- [Offline fixture validation](#offline-inventory-fixture-validation)
- [Release qualification](#release-qualification-summary)
- [Byte-diff interpretation](#byte-diff-interpretation)
- [Research commands](#research-commands)
- [Developer quality gate](#developer-quality-gate)

For the evidence behind a claim, see [project status](../overview/project-status.md)
and the [release notes](../release-notes-1.1.0.md).

## Continue a playthrough on the other platform

This is the default. `snes-to-ds`, `ds-to-snes` and `auto-snes-to-ds` use the campaign
profiles (`chrono_trigger.ds.campaign`, `chrono_trigger.snes.campaign`) unless
`--target-profile` says otherwise. They carry the whole story state of the source save
(events, location, party and key items) together with the player state. Choose a
destination template with a populated, checksum-valid selected slot; create a normal
in-game save there first if it is unused. Its story and location do not need to match
the source: the campaign profiles replace them. The template supplies DS-only history
(DS minimap, bestiary, DS-exclusive dungeon progress), other unowned state and the other slots.

```sh
ct-convert snes-to-ds \
  --snes source.srm --snes-slot 1 \
  --ds-template my-ds-save.sav --ds-slot 1 \
  --out continued.sav --json-report forward.report.json

ct-convert ds-to-snes \
  --ds source.sav --ds-slot 1 \
  --snes-template my-snes-save.srm --snes-slot 1 \
  --out continued.srm --json-report reverse.report.json
```

To keep the destination save's own story and move player state into it instead, pass
`--target-profile chrono_trigger.ds.default` or `chrono_trigger.snes.default`. A refused
campaign conversion names that fallback in its error. The ids
`*.campaign_experimental` remain as aliases.

- The source must be saved on the world map or on a save point, at any point up to
  the final battle. During the Blackbird confiscation the stashed gear is translated
  between the platforms' encodings; a stashed DS-only item is left empty on SNES and
  returns to the DS stash through the sidecar. If the gear was already recovered on SNES,
  the piece also goes to the first free DS bag entry of its category, to re-equip there.
- DS-only items cannot exist on SNES. Going to SNES they are left out of the bag,
  and DS-only gear is unequipped with the character's stats recomputed for the gear
  that is left (as the SNES menu would). The report lists each item as a loss, and the
  sidecar keeps it: converting the SNES save back to DS re-equips the gear if that slot
  is still empty and puts bag items in the first free entry of their category. A DS
  destination keeps its own DS-only bag and key items, and DS-only gear its characters
  wore moves into its bag when the SNES loadout replaces it.
- The report's `story.stage` is `campaign`, and `story.writes` lists every story write.
  SNES save counts above 99 clamp to the DS maximum and are reported as a loss; the
  restoration sidecar written next to `--out` restores them on a later return.
- A few locations behave as they do natively after loading: a save recorded one tile
  off its save point loads off the tile, and the DS hides the Tyranno Lair save point
  until its floor switch is pressed.
- What is verified, and how, is in the
  [campaign validation record](campaign-differential-validation.md); play after a
  conversion is recorded in `data/playthrough_results.json`.

## Optional title New Game+ unlock

Add `--unlock-new-game-plus` to `snes-to-ds`, `ds-to-snes` or `auto-snes-to-ds`
to enable the destination file's title-screen **New Game+** entry. It is off by
default, including for every capability profile. Use it with the same source,
template and selected slots as an ordinary conversion; `--dry-run` previews it.
For example, add it to either conversion command above before `--out`.

The source must prove at least one finished game through one or more of:

- Its own file-level title gate: nonzero SNES raw `0x1FE2`, or nonzero DS `0x7859`
  in a native settings record with a valid type, length, version and checksum.
- The selected source slot's New Game+ latch, event `0x1CF` bit `0x10`.
- A selected DS source slot's cycle event `0x1FB` holding all bits `0x45`.

The report and stderr name every proof found. Without proof the unlock is skipped:
the command warns and writes the conversion without it (exit 0).
An already unlocked destination retains its nonzero gate and is reported as such.
An unsupported DS destination settings type, length (`0x7D8`) or u16 version
(`0x000B`) refuses the flag with exit 2, even if its gate is already nonzero.

This option explicitly owns a **file-level byte outside the selected slot** under
`title_unlock`: SNES `0x1FE2` becomes `FF`, or DS `0x7859` becomes `01`, only when
zero. The DS writer also recomputes the settings record's four-byte checksum at
`0x7828`. That checksum covers bytes `0x782C..0x7FFF`; the SNES title byte has no
checksum (native completion changed only that byte). The plan and report list the
file write. Other settings, adventure clear counts, unselected slots and unowned
bytes remain preserved, and a DeSmuME template keeps its wrapper. No sidecar entry
is needed for this permanent unlock. These proofs identify a clear, not a specific
ending or exact clear count. [Native evidence](../../data/ngplus_title_evidence.json).

## Preview and write

Install the CLI as described above. All paths
below are placeholders and all slot numbers are **1-based, from 1 through 3**.
Use raw SNES `.srm` and DS `.sav` saves. The forward command also accepts a
DeSmuME `.dsv` template and preserves its wrapper by default. The reverse command also accepts valid DeSmuME `.dsv` sources directly.
Malformed recognizable wrappers refuse; no extraction recipe is needed.

The shorter `ct-convert convert SOURCE DESTINATION` detects direction. Omit slots
only when exactly one is usable per file; otherwise pass `--source-slot N` and
`--destination-slot N`. The directional commands use `--snes-slot` and `--ds-slot`.
Omitting `--out` writes `<destination-stem>-continued.<ext>` beside the destination.
A dry run prints a short summary; add `--print-plan` for the full plan JSON.
`--keep-destination-story` selects the platform's `*.default` profile.

Choose populated, checksum-valid source and destination slots. Without
`--target-profile`, the campaign profiles continue the source story and location.
Only when using `chrono_trigger.ds.default` or `chrono_trigger.snes.default` should
you choose a template whose story/location you want to retain. Preview with the
same profile you intend to use for the write:

```sh
ct-convert snes-to-ds \
  --snes source.srm --snes-slot 1 \
  --ds-template template.sav --ds-slot 1 \
  --dry-run --json-report forward.report.json

ct-convert ds-to-snes \
  --ds source.sav --ds-slot 1 \
  --snes-template template.srm --snes-slot 1 \
  --dry-run --json-report reverse.report.json
```

Inspect the report for losses, preserved fields and unresolved decisions. To
write the reviewed plan, rerun the same command replacing `--dry-run` with
`--out result.sav` (forward) or `--out result.srm` (reverse). A dry run can write a
JSON report; it does not write a converted save. Keep the original inputs and
load the result in the destination game, then make a normal save and reload it.
Successful parsing alone does not establish that gameplay continues correctly.

### Choose the write surface deliberately

| Command or profile | Behavior |
|---|---|
| `snes-to-ds` / `ds-to-snes` without `--target-profile` | Use the campaign profiles: the source's story, location, party, key items and complete player state ([above](#continue-a-playthrough-on-the-other-platform)). |
| `chrono_trigger.ds.default` / `chrono_trigger.snes.default` | Keep the template's story; transfer confirmed characters/techs, time and ordinary inventory (forward merges, reverse replaces shared counts). `chrono_trigger.ds.safe_v2` is a compatibility alias. |
| `chrono_trigger.ds.safe_v1` | Names, gold/save count and guarded party order only (the manual forward default before October 17, 2026). |
| `auto-snes-to-ds` | Uses the campaign profile and chooses a curated template subject to selection policy; requires local catalog save payloads. |
| Either `source_inventory` profile | Source-exact ordinary quantities, including zero; stricter inventory rejection rules below. |
| `*_experimental` profiles | Only exact admitted save families and their documented coupled writes; never a general progression switch. |

Profile names are destination-specific. In particular,
`chrono_trigger.snes.safe_v1` is a legacy no-write scaffold, not the reverse
counterpart of the forward conservative profile. `ds-to-snes-report` is also a
separate, narrower template-free report workflow; use `ds-to-snes --dry-run`
with the actual template to preview a real reverse conversion.

## DS wrapper options

Forward output matches the manual DS template format by default. Use
`--output-raw` or `--output-dsv` to override the output format. If input wrapper
detection is ambiguous, use `--template-raw` or `--template-dsv`. A malformed
recognizable `.dsv` is rejected instead of silently treated as raw data.

### Return from a `.dsv` save

After saving in the DS game and closing the emulator, pass the `.dsv` directly:

```sh
ct-convert convert continued.dsv my-snes-save.srm --dry-run
```

The restoration file beside `continued.dsv` is found automatically. Use
`--sidecar-in PATH` if you keep it elsewhere. Remove `--dry-run` after reviewing
the summary. The output defaults to `my-snes-save-continued.srm`; existing saves,
restoration files and reports require `--force` to replace.

## Reverse DS → SNES details

See [reverse representability](reverse-representability.md) for the field-by-field
contract. For source-only diagnostics, without choosing a template:

```sh
ct-convert ds-to-snes-report \
  --ds source.sav --ds-slot 1 --json-report reverse-report.json
```

This defaults to the narrower `chrono_trigger.snes.report_v1` profile. It does
not preview the template-dependent writes of `ds-to-snes --dry-run`.

Unrepresentable equipment or EXP preserves the entire destination character.
Tech state transfers as a guarded unit, preserving opaque bits. Active-party
changes under `chrono_trigger.snes.default` only reorder the same unique members;
other changes preserve the target and report loss. Under that profile, story/location
and party availability remain template state. The campaign profiles carry these
from the source. For `*.default` party reordering, inactive roster bytes `0x80..0x86`
retain a character identity and are preserved at their template positions.
A departure encoding such as `[00,02,84]` therefore
decodes as Crono and Lucca; reordering them leaves `84` intact. Inactive holes do
not hide later active members. Unknown IDs `0x87..0xFF` or missing/inconsistent
native positions prevent sparse-party reordering. The inactive departure roster
has been observed in normal saves and fresh
reloads on both platforms; see [rescue evidence](rescue-progression-evidence.md).
This does not validate arbitrary party compositions or recruitment checkpoints.

Names that cannot fit the destination encoding preserve that individual template
name and report the lost source text. SNES has five encoded glyphs plus a terminator; DS has ten
Shift_JIS bytes. For example, four SNES ellipsis glyphs expand to twelve periods
and cannot fit the DS field. See [partial round-trip invariants](roundtrip-invariants.md).

The experimental exceptions are described below. Reverse JSON reports
describe each unsupported field and DS-only loss:

- DS-only/unmapped items are reported as losses.
- Silver Points and Cat Food exist on both platforms. Under `snes.default` their
  target values are preserved and reported explicitly; the campaign profiles carry
  them with the event buffer. See the [fair-history audit](fair-history-validation.md).
- Inventory counts clamp to 99 with loss; over-capacity or malformed inventories
  block bag writes. Under `chrono_trigger.snes.default`, source key-item differences
  are reported while template key items are retained; campaign carries source keys.

The strict source inventory profiles reject the uncertain inventory cases above
instead of clamping or dropping them; their contract is described below.

## Restoration sidecars

`snes-to-ds`, `auto-snes-to-ds` and `ds-to-snes` keep values the destination
cannot hold, so the return trip can put them back. Restorable values are
character and Epoch names (unrepresentable names, and DS full-width text narrowed
for SNES), DS gold above the SNES limit, over-limit raw DS time under player-only
profiles, SNES save counts above the DS cap
of 99, DS-only items (bag and
key items left out on SNES and gear unequipped there), and DS-only history: minimap,
area, music, item, tech and bestiary registries, Extras unlocks and DS-only event bits,
merged back by OR, and the Arena of the Ages monster and DS-only area progress, restored
exactly ([rules](ds-history-validation.md)), together with the adventure clear count
(including zero). The count does not unlock New Game+ on the title screen. Reports
group DS record keeping beyond fresh-game initialization into one loss, with separate
Arena monster/training and DS-area progress losses when present. On an unbound
SNES → DS transfer, the report names the destination history inherited by the output.
Sub-second SNES time
and other reported losses are not restorable.

SNES → DS also captures validated bag order, including interspersed key items: a bound return sidecar puts surviving items back in that order, then new items in DS order, keeping the returning save's counts and membership (campaign and `*.default` profiles).

- A real write with such values also writes `<--out name>.saveconv.sidecar.json`,
  e.g. `result.srm.saveconv.sidecar.json`
  ([schema](../../schemas/conversion-sidecar.schema.json)). If that file already
  exists, replacement requires `--force`; an empty restoration file supersedes
  the older one so it cannot describe an older output. Dry runs write no sidecar. Sidecars are written as schema
  version 2, which adds the [story baseline](#story-transport-report-stage-0);
  version 1 sidecars still load and restore unchanged.
- A return trip reads `--sidecar-in PATH`, or else
  `<source name>.saveconv.sidecar.json` when present, otherwise exactly one matching
  restoration file in the source folder. A `.dsv` restoration file binds to the
  save inside the wrapper, including when that wrapper is used directly.
- The sidecar binds only when it names the same game, the source platform as
  its export target, the destination platform as its export source, and the
  source slot as its exported slot. Its `lineage` records play time, save count
  and each character's total EXP from the exported slot; the source must hold
  every one at or above those values, because play only raises them. A lower
  value means the file beside the source belongs to an older or different save.
- Each entry is restored only when the returning save still holds exactly the
  exported value and the return plan already writes that field. If the player
  changed the field, the played value wins. Profiles that do not write a field,
  such as time under `safe_v1`, leave it unrestored. A restored field is not
  captured again, so the next sidecar describes what was actually written.

Lineage is a plausibility check, not proof: a different save that has since
passed every recorded marker could still bind, and would then restore only
fields whose values still equal the exported ones. Keep sidecars with their saves.

| `--sidecar` | Behavior |
|---|---|
| `auto` (default except `strict`) | Write and read as above. A discovered sidecar that is unreadable or does not bind is ignored and reported; a bad `--sidecar-in` is an error. |
| `required` (`strict` default) | As `auto`, but an unreadable discovered sidecar is an error, and so is any loss no capture covers. A readable discovered sidecar that does not bind is still ignored. |
| `off` | Neither read nor write; rejects `--sidecar-in`. A write is refused only when an existing sidecar beside `--out` would bind to the new output; any other existing file there stays untouched. |

The report `sidecar` object lists `captures`, per-field `restorations`
(`restored`, `played_value_kept`, `not_written`, `unrepresentable`,
`unsupported_field`), the considered `input` and the written `output_path`.
`sidecar_recommendation` appears only when the plan has captures, and names the
`entries` a real write would store. Keep original saves; a sidecar recovers only
these fields.

## Output file protection

Save outputs and reports must use distinct paths from their inputs and from
each other. The CLI rejects existing hard-link aliases and conservatively treats
case-only or Unicode-normalization differences as the same path, including when
neither output exists. This naming restriction also applies on case-sensitive
filesystems.

Conversion and batch report writes are staged beside their destinations. Handled
write failures and interruptions restore previous files; if recovery fails,
backup files are retained for recovery. This does not make a multi-file commit
atomic across a process kill or power loss. Batch reports protect every manifest
fixture and eligible catalog template, including fixtures that produce no SNES
planning entry. Reverse reports also protect their decisions file. Offline
transport validation rejects reports that alias its manifest or input saves.
Sidecar paths below join the same alias check and staged commit.

### Recover after an interrupted write

A power loss can leave the save, report and sidecar from different attempts.
An existing output alone does not prove that the conversion finished.

1. Copy the original inputs, template, output, report, sidecar and any hidden
   backup files into a separate recovery directory before another conversion
   or emulator save overwrites them.
2. A handled rollback failure prints the paths it could not restore. Backups
   use `.<destination name>.<random suffix>.bak` beside each destination, for
   example `.result.sav.<random suffix>.bak`. A backup may contain the previous
   destination; identify it using your retained hashes or original copies.
   Do not assume the newest backup is the right save or rename an unidentified
   file over your only copy.
3. Prefer rerunning from the preserved source and template with new output,
   report and sidecar names. Preview the same slots and profile first. If you
   restore a known previous result instead, restore its matching report and
   sidecar together; a sidecar from the interrupted attempt may describe a
   different exported save.
4. Review the source/template paths and slots, losses and sidecar binding in
   the new report. Load the selected slot in the destination game, make a normal
   save and reload it before continuing play.

Handled write/rollback failures have automated checks. A separate
[process-kill qualification](../../data/process_kill_recovery_qualification.json)
interrupts synthetic conversions with SIGKILL after nine completed file-replacement
boundaries on macOS. Existing artifacts remain recoverable by hash, and rerunning
the preserved inputs into fresh filenames reproduces the output, sidecar and
report. A portable abrupt-exit regression also passes against the installed
wheel. Interrupted destinations can be absent or incomplete, so the files must
still be checked together. Filesystem power-loss durability, interruption inside
a rename and concurrent writers remain unverified. The converter does not restore
unsaved emulator memory; resume from a preserved normal save.

## Current fidelity boundary

The campaign and `*.default` profiles transfer current/base/effective HP, MP, level,
total and remaining EXP, growth baselines, base/current stats, and supported equipment; see
[character validation](character-fidelity-validation.md).
Stored derived stats (current stats, attack, defense, effective max HP) are written as
the target menu derives them, so the platforms' different caps hold (a Third Eye evade
is uncapped on SNES, 99 on DS). A character whose stored values its own menu would not
reproduce keeps them as stored; every native corpus save is consistent. A DS battle
reads stored max HP and defense, while the SNES rebuilds every derived stat in battle.
The campaign profiles carry the story counter and magic access with the event
buffer and re-plan learned techs and TP from the source
([campaign story](../overview/mapping-matrix.md#experimental-campaign-story)).
Under the `*.default` profiles, learned techs, TP and magic access transfer together
when confirmed and all loadouts are representable, and only when the source and
template already grant the same magic access. Spekkio grants magic together with
the story counter, which stays with the template under these profiles, so a source
on the other side of Spekkio keeps the template's whole tech unit and reports each
skipped field as a loss ([probe](../research/magic-access-default-risk.md)).
When SNES → DS conversion transfers them, it also
owns the DS Extras (Dojo) tech-list registry (slot `0x20BB`, 15 bytes). It writes
the template's bits OR the bits the game derives from the tech masks it already
owns and the output's joined mask, and never clears a bit. Every DS profile that
owns `characters` does this: `default`, `safe_v2`, `source_inventory` and the
Cathedral, rescue, cat/candy, Silver Points, household and campaign experimental
profiles. `safe_v1` and plans that preserve template techs leave
the registry alone. Under the `*.default` profiles, story/location progression comes from the template;
their forward inventory merging also retains template-only items. The campaign
profiles and the opt-in source inventory policy below remove shared ordinary items
absent from the source.

The selected destination slot must have a valid checksum on either platform.
Non-target empty or invalid slots stay byte-identical; the writers do not repair
them. (Until October 17, 2026 the SNES writer also required the other two slots
to be valid.)
`template_band_validation` is parser/classification evidence, not proof of
battling, event advancement, or an in-game save/reload round trip.

## Report shape

`--json-report` writes the machine-readable conversion report described by:

- [conversion-report.schema.json](../../schemas/conversion-report.schema.json)

High-value fields:

- `status`: `ok`, `warning`, or `error`
- `meta`: source/target format, target profile, source slot, target slot. Report
  slots are zero-based, so CLI slot `1` appears as `0`. CLI reports also include
  `meta.source_file` and `meta.template_file`, each with an absolute `path` and
  `sha256` of the exact file bytes used (including any `.dsv` wrapper). Real writes
  add `meta.output_file` with the output path and hash; dry runs omit it. The
  template-free `ds-to-snes-report` includes only `meta.source_file`.
- `outcome_summary`: concise grouped summary of what transferred, what stayed preserved, what remains blocked, and the current continuation posture
- `sidecar_recommendation`: whether the plan recommends a lossy sidecar, which filename suffix it expects, and which payload sections would be needed
- `sidecar`, `sidecar_written`: restorable values captured, restorations applied, and sidecar files read or written; see [restoration sidecars](#restoration-sidecars)
- `story`: story checks (world-save test, join, delta and admission verdicts) and campaign write details; see [story transport report](#story-transport-report-stage-0)
- diagnostics: detailed field-path and planner output for exact ownership, preserved template details, and blocked reasons
- `issues`, `assumptions`, `losses`, `warnings`: why the run was not exact
- `byte_diff_summary`: changed ranges for the emitted artifact
- `template_compatibility`: progression-band-aware scoring of the selected DS
  template against the SNES source

For default forward migration runs, pay special attention to:

- `meta.target_profile`: `chrono_trigger.ds.campaign` unless another profile was chosen
- `outcome_summary`: the first thing an operator or UI should read
- `outcome_summary.resolution_status`: `resolved` or `needs_decision`
- `outcome_summary.preservation_posture`: why preserved fields stayed on the
  target template:
  `source_absent`, `unresolved_mapping`, `archive_exhausted`, or
  `blocked_on_new_evidence`
- `issues`: preserve-target cases such as DS-exclusive template items
- `losses`: clamped counts, unmapped SNES IDs, and capacity overflow
- diagnostics only when needed: `mapped_fields`, `preserved_target_features`, and `blocked_field_groups`

For progression-aware runs, also pay attention to:

- `outcome_summary.continuation_status`: `trusted`, `risky`, `blocked`, or `unknown`
- `outcome_summary.resolution_status`: whether the plan is executable yet or still waiting on unresolved decision requests
- `template_compatibility.classification`: `compatible`, `risky`,
  `incompatible`, or `unknown`
- `template_compatibility.source_band` and `target_band`: the current coarse
  progression buckets inferred from trusted map/position anchors, with map
  `502` treated only as supporting evidence
- `template_compatibility.reasons`: why the template was considered safe or risky

This scoring is conservative and template-oriented. It does not mean
the converter owns DS story/event writes; it means the chosen template looks
more or less believable as a preserved progression anchor.

Any non-`compatible` template verdict raises report severity to at least
`warning`, even when the owned write plan itself is otherwise clean.

Treat `outcome_summary` as the operator-facing surface. The lower-level arrays
like `mapped_fields`, `preserved_target_features`, and
`blocked_field_groups` remain in the report so automation and debugging can
inspect exact planner output without forcing users to read raw internals first.

A `trusted` continuation label describes the catalog and parser policy, not a
completed gameplay certification. Post-write `template_band_validation` can be
`matches_template`, `shifted`, or `unknown`. It is `null` on dry runs and reverse
runs. An unknown
band does not imply that DS parsing failed; the decoded map/position may simply
fall outside the supported classification model.

`sidecar_recommendation` does not mean a sidecar was written; `sidecar_written`
and `sidecar.output_path` do. Review reported losses directly. For policy flags and decision bundles, see the
[mismatch policy](mismatch-policy.md).

## Source-exact ordinary inventory profiles

Use `chrono_trigger.ds.source_inventory` or
`chrono_trigger.snes.source_inventory` when ordinary bag quantities should
exactly follow the source, including an item consumed down to zero, while keeping
template story. The campaign profiles already carry source-exact shared ordinary
quantities. `chrono_trigger.ds.default` merges with the template;
`chrono_trigger.snes.default` retains its replacement/preservation policy.

```sh
ct-convert snes-to-ds \
  --snes source.srm --snes-slot 2 \
  --ds-template template.sav --ds-slot 1 \
  --target-profile chrono_trigger.ds.source_inventory \
  --out result.sav --json-report inventory-forward.report.json

ct-convert ds-to-snes \
  --ds source.sav --ds-slot 1 \
  --snes-template template.srm --snes-slot 2 \
  --target-profile chrono_trigger.snes.source_inventory \
  --out result.srm --json-report inventory-reverse.report.json
```

Replace `--out ...` with `--dry-run` to inspect first. Both selected slots must
have valid checksums and clean raw inventories; the destination's other slots may be
in any state. DS-only items are left out on SNES, reported and kept in the restoration
sidecar. Unknown/dummy IDs,
duplicates, half-empty ID/count pairs, wrong DS categories, counts above 99, or
nonzero DS ordinary fourth bytes prevent output. The strict policy does not
clamp counts or retain uncertain ordinary entries. Key IDs/counts stay at their
template byte positions, DS fourth bytes remain unchanged, and genuine source
key differences are reported. Story/location stays template-owned under these
profiles.

The shared item crosswalk is corrected for all profiles: SNES `BD..CF` are
consumables, while `D0..E7` are DS-key-category items. Petal/Fang/Horn/Feather/Seed
remain with the template keys; Pendant is SNES `D6` → DS `5007`. See the
[inventory contract](inventory-merge-design.md) for the ROM evidence and exact
ownership rules.

## Catalog-assisted forward workflow

Auto-selection is useful when the curated DS save files already exist locally.
The package ships catalog metadata, **not those save payloads**. A fresh install
can use the manual commands above with the user's own saves. Catalog paths
resolve from the working directory; without the payloads, `auto-snes-to-ds`
exits `2` with a missing-file error. See the
[template catalog](template-catalog.md) for available anchors and their limits.

```sh
ct-convert validate-ds-template-catalog
ct-convert auto-snes-to-ds \
  --snes source.srm --snes-slot 1 \
  --dry-run --json-report auto.report.json
```

After review, replace `--dry-run` with `--out result.sav`. Auto-selection ranks
catalog anchors and reports the selected template, family, party match,
spawn-safety policy and grouped outcome. It rejects an incompatible best choice.
A risky, unknown, supporting-only or conditionally safe choice requires
`--allow-untrusted-template` for a real write; dry-run remains available for
inspection. An override does not establish gameplay safety.

Useful options are `--exclude-supporting-only`, `--output-dsv`, and an explicit
`--target-profile`. `--output-raw` is the default for catalog templates.

## Rank curated DS templates

```sh
ct-convert rank-ds-templates --snes source.srm --snes-slot 1 --top 3
```

Add `--exclude-supporting-only` to hide supporting candidates. The JSON output
contains `source`, normalized `source_party`, inferred `source_band`, and
`ranked_templates`. Each candidate exposes compatibility reasons, policy,
`selection_summary` (`trusted`, `override-only`, `blocked`), a recommended
command, party match, family and spawn profile.

Ranking considers compatibility, party shape, selection role and spawn safety;
within a tied tier it uses tracked family cues and shows distinct families
before additional slots from the same family. The [catalog reference](template-catalog.md)
explains these inputs. They rank preserved progression anchors; they do not
transfer source story state.

## Validate the curated template catalog

Before relying on local curated template files, validate the tracked catalog
metadata against the raw bytes available on this machine:

```bash
ct-convert validate-ds-template-catalog
```

Use `--root <path>` when running outside the repository root, because catalog
template paths are stored relative to the repo. Use
`--exclude-supporting-only` when you only want to check templates that can be
selected without supporting-only entries.

The command prints JSON and returns a non-zero exit code when any catalog entry
is missing, has an invalid checksum, or decodes to a different active party,
map, position, or progression band than the catalog claims. This is the
preflight check for local template provenance before batch migration or
controlled fixture analysis.

## Batch auto-migration dry runs

Use the SNES fixture manifest batch runner when you want to see how the current
auto-selection model behaves across a corpus:

```bash
ct-convert batch-auto-snes-to-ds \
  --manifest local-data/path/to/fixtures.snes.manifest.json \
  --dry-run \
  --out-report batch.auto-snes-to-ds.report.json
```

The command validates the fixture manifest, runs the same curated-template
auto-selection path for each occupied SNES raw slot, and writes one aggregate
JSON report. Each entry records the inferred source band, selected template,
template compatibility, outcome summary, and any per-slot failure. The command
exits `1` when any entry fails, after still writing the report. Template paths
resolve from the working directory unless `--template-root` is given.

Batch mode is intentionally dry-run-only for now. Real output fan-out still
needs an explicit output directory and naming policy before it should write
multiple DS saves.

Summarize one or more batch reports when you want the corpus-level decision
surface instead of per-slot detail:

```bash
ct-convert summarize-batch-auto-snes-to-ds \
  batch.auto-snes-to-ds.report.json
```

The summary groups source bands, selected templates, template families,
compatibility classes, continuation statuses, blocked groups, and risk entries.
Use this output to decide whether the next work is more DS templates, better
SNES banding, compatibility-score changes, or controlled progression fixtures.

## Opt-in Cathedral checkpoint profiles

`chrono_trigger.ds.cathedral_experimental` and
`chrono_trigger.snes.cathedral_experimental` add a narrow checkpoint transition
to the corresponding character/resource write surface and require the strict
ordinary inventory policy above. Default story ownership remains unchanged.

Only recorded US save families are accepted. SNES sources include the recorded
pre-organ, post-organ and `post_organ_return` families. DS sources include the
independently played post-organ church save and the corrected
`post_organ_treasure_return`. The older DS pre-organ and post-organ converted
references lost pickup flags and are now rejected; see
[reference provenance](../../data/checkpoint_reference_provenance.json). The
destination is the original pre-Frog template.
Both selected slots need valid checksums. Fingerprints retain event state,
location, roster, key state, and opaque bytes. Validated ordinary IDs/counts are
normalized. SNES hashes an ordered key projection so normal bag sorting can move
keys without changing checkpoint identity; output key positions remain intact.
DS key-array bytes and every fourth byte stay bound.

Other exclusions cover documented player fields, DS checksum bytes, proven
battle scratch, and the ROM-identified SNES menu/battle RNG byte `0x5AD`.
Secondary locations remain exact: the additional SNES return reference records
its observed secondary X instead of masking it. Changing an arbitrary byte can
still reject a save at the same visible chapter. See the
[checkpoint model](../../data/cathedral_checkpoint_model.json) for exact masks.

The profile writes story counter `0x15`, the recorded organ state at event
`+0xFF` (`0x00` or bit `0x10`), the complete nine-entry roster, joined mask
`0xE8`, three pickup bits (`event04&40`, `event1E&08`, `event1D3&08`), and X/Y
`(25,35)` on the already matching map `0x01F1`. It requires
complete character, equipment, name, tech, and ordinary inventory writes. A failed fingerprint,
missing coupled write, or loss/preservation in those coupled fields produces an
error and prevents output; it does not fall back to a partial conversion.

Preview with explicit templates and one-based slot numbers:

```sh
ct-convert snes-to-ds \
  --snes post-frog.srm --snes-slot 2 \
  --ds-template pre-frog.sav --ds-slot 1 \
  --target-profile chrono_trigger.ds.cathedral_experimental \
  --dry-run --json-report cathedral-forward.report.json

ct-convert ds-to-snes \
  --ds post-frog.sav --ds-slot 1 \
  --snes-template pre-frog.srm --snes-slot 2 \
  --target-profile chrono_trigger.snes.cathedral_experimental \
  --dry-run --json-report cathedral-reverse.report.json
```

Use the actual fingerprint-matching saves; the filenames above are placeholders.
To write an accepted plan, replace `--dry-run` with `--out result.sav` (forward)
or `--out result.srm` (reverse). Inspect errors and preserved state in the report.
The [checkpoint validation](cathedral-checkpoint-validation.md) separates static
scene evidence and observed gameplay. This profile does not support arbitrary
checkpoints, whole event-buffer copying, or general story/location transport.

The recorded profile-driven round trip passed: forward output loaded in DS,
opened the organ, battled, saved, and reloaded; that played DS save then converted
into the original pre-Frog SNES template, retained the open passage without
replaying recruitment or the organ, battled, saved, and freshly reloaded.
That recorded trajectory used no manual save patches or savestates. It validates
that bounded checkpoint, not an indefinitely repeatable playthrough. Consult the
linked validation record for the separately observed scope of later inventory
policy changes.
The September 26 castle-chest correction passed DS empty-chest interactions and
a game-written DS return to SNES with battle/save/fresh reload. A subsequent
audit also identified the Guardia Forest Power Tab/Strength Capsule flag. Its
source state now accompanies the bag and character stats. Its DS immediate
save/fresh reload and tested no-award forest interactions pass; the game-written DS return also passed SNES battle/save/fresh reload.

## Experimental rescue checkpoint

`chrono_trigger.ds.rescue_experimental` and
`chrono_trigger.snes.rescue_experimental` select the separate post-rescue,
post-farewell checkpoint before Marle rejoins. Use the same explicit-template
commands above with the rescue profile and an admitted rescue source. The target
is still the original pre-Frog reference. Earlier Cathedral sources, incomplete
farewell state and later Marle-recovered saves are not interchangeable.

The profile writes counter `1C`, farewell, Hall-latch and puzzle state, three
source pickup bits, the full roster/joined mask, and world-map X/Y `(35,26)`.
Complete coupled player/inventory transfer is required; all fingerprint masks
remain unchanged. Fair/trial history and secondary locations remain target-owned.
See [rescue evidence and acceptance](rescue-progression-evidence.md) for the
recorded successful immediate reload, castle/Marle/battle and Cathedral revisit
checks in both directions, with their exact limitations. These results apply to
the recorded references, not arbitrary post-rescue saves.

## Experimental cat and candy history

The opt-in profiles `chrono_trigger.ds.cat_candy_experimental` and
`chrono_trigger.snes.cat_candy_experimental` exchange cat and candy choices
between four exact reviewed post-Marle save families at world `(35,26)`.
Use the explicit-template commands with the appropriate destination profile;
check the dry-run report before writing. Unknown references reject the entire
conversion, including nearby saves with changed trial, household, key or opaque
state. A matching location or story counter is insufficient.

These profiles transfer source-exact ordinary inventory and complete confirmed
player state, and reject reported losses or missing play-time writes. They own
only the two cat-history bits and the coupled candy complaint/testimony bits.
Other fair choices, Silver Points, Cat Food, keys, story progression and position
remain target-owned. They cannot be combined with checkpoint advancement.
The [validation record](cat-candy-transport-validation.md) identifies exact
references, completed trial/parcel routes and their limits; this is not general fair-history or
whole-campaign transport.

## Experimental Silver Points

Use `chrono_trigger.ds.silver_points_experimental` or
`chrono_trigger.snes.silver_points_experimental` with an explicit template to
exchange the fair balance between the reviewed story `08`, world `1F0` save
families. Inspect `--dry-run` first. A matching chapter and position alone is
insufficient: unknown retained state rejects output.

The profile accepts balances from 0 through 200, requires matching household
state and complete loss-free player transfer, and adds only the Silver Points
byte to the source-exact inventory profile. The report shows source and template
trial-history bytes `54/55`; the template's choices remain in the output.
Cat Food, cat population, prizes, keys, story and location also remain with the
template. This profile cannot be combined with cat/candy or checkpoint writes.

The [currency validation record](silver-points-transport-validation.md) identifies
accepted references and actual save/reload and spending checks. Arbitrary fair
saves, suspended scenes and later campaign states remain outside this contract.

## Experimental household

`chrono_trigger.ds.household_experimental` and
`chrono_trigger.snes.household_experimental` are experimental. Converted
households from the recorded families are accepted in play, within the limits in
the [household validation](household-transport-validation.md). With an explicit template they copy the source's cat
count, prize/won-cat flags, clone flags and Cat Food (events `53/5D/5E/5F`) as
one unit, on top of the source-exact inventory profile. Only the recorded
native fair saves listed in `data/household_transport_model.json` are admitted as
source or template; other saves are rejected. Inspect `--dry-run`
first; its warnings show the source and template household values.

The whole conversion is rejected, with the reason in the report, for
out-of-range household values, prize or clone flags for characters the template
has not recruited, a won cat with fewer than two joined template characters, the
Clone revival route (`7C&01`, `14F&01` or the Clone key) in either save, a template
saved inside the fair, or an incomplete player-state transfer. It cannot be
combined with checkpoint, cat/candy or Silver Points profiles; Silver Points and
story stay with the template. See the
[mapping matrix](../overview/mapping-matrix.md#experimental-household).

## Story transport report (stage 0)

The remaining sections describe research, historical contracts and development
checks. They are not required for a normal campaign conversion.

Every `snes-to-ds`, `auto-snes-to-ds` and `ds-to-snes` report, dry runs
included, has a `story` object. With the campaign profiles (the CLI defaults),
`stage` is `campaign` and `writes` lists every campaign-story write that changes a
byte: event, location, roster, joined-mask, DS key-list and DS-derived bytes.
Under `chrono_trigger.ds.default` and `chrono_trigger.snes.default`, story, keys,
roster and location come from the template. Their `story` object is stage 0 of the
[story-transport design](../research/story-transport-design.md#stages): its checks
are report-only, `writes` is `none (stage 0)` and it adds no plan writes. The story
report section does not change those profiles' output bytes.

For campaign story writes, each entry has `field`, slot
`offset`, event `index` (`null` for writes that are not event bytes), and the `template`
and `written` values. Reports written before October 17, 2026 by the
[retired](#retired-story-history-and-crossing-profiles) story-history and story-crossing
profiles name stages `1a` through `3b`. The checks below are unchanged.

- `world_save`: the per-platform world-save test for source and template. It
  requires a primary map in `0x1F0..0x1FF` and events `0x1CF`, `0x1ED` and
  `0x197` at 0; DS also needs `0x204A=5`, `0x2050=0`, `0x2129` equal to `0x00`
  or `0x01` (the values observed at world saves; field saves set bit 7) and
  `0x2052..0x2055` equal to the primary X×8, Y×8. `problems` names each failed
  condition. The join and the delta's record check apply the same test.
- `join`: whether source and template are story-equivalent (first hop). The
  `verdict` follows the design. The two saves must have equal events outside
  *admitted* history and pickup entries. They also need equal roster, joined
  mask, keys and primary tuple, and both must pass the world-save test. The
  template must hold no pickup bit the source lacks. A differing history byte that
  is only nominated therefore makes the pair `not_equivalent` at stage 0.
  `equivalent_modulo_nominated_history` repeats the check with nominated history
  set aside. It is informational only and never authorizes a write. `history`
  lists the differing history bytes a join would carry, each with its admission
  verdict.
- `delta`: computed when a bound sidecar carries a story ancestor
  (`governing_check: delta`).
  - `fork_check` compares the template's settled-slot hash with the recorded
    origin.
  - `story_counter` checks that event `0x000` did not fall.
  - `events` lists each index that differs from the ancestor, with its bits and
    admission verdict.
  - `fields_changed` names roster, keys or location fields that moved.
  - `verdict` is `no_change`, `admissible` or `rejected`, with `reasons`. As
    `verdict_rule` states, it applies the design's general return rule under the
    packaged admission table and no profile or stage scope. Under table version 10
    a stage-2a to 3b change (counter, Arris Dome, Proto Dome, Factory, End of
    Time arrival, Truce Canyon pillar, Jerky chain, Zenan Bridge, Heckran Cave,
    vortex, Spekkio or Medina arrival bits) can read `admissible` even when the
    active profile does not write it. The plan's writes and issues are
    authoritative for what is written.
  - `stage_1_scope` flags what the narrower stage 1 would forbid: a changed
    counter, roster, joined mask, keys or primary map, and non-history events.
    `within_scope` is true when none applies.

  Without an ancestor, `status` is `no_ancestor`. A sidecar story that is
  missing, malformed or undecodable gives `unreadable` and `rejected`; field
  restoration from that sidecar still proceeds.
- A bag the decoder cannot fully read leaves the key multiset unknown, so the
  join and delta report `keys are unknown` instead of comparing keys. This
  covers DS-only, duplicate or out-of-range items.

Admission verdicts come from the
[admission table](../../src/saveconv/data/story_admission_table.json): `admitted`,
`nominated` (census or static evidence only), `value_not_observed`, `held` (the
inferred prison bytes `0x190`, `0x191`, `0x199`), `scene` (never written) or
`unlisted`. Table version 10 has one pickup entry per chest record. It admits the
stage 1a bits (chests 9, 24, 28, 30, 109, 110, 111, 208, 235 and 246 and the
Truce Inn flags `0x144&04/08/10/20`), chest 119 (change S1 of the stage 2b
plan), the stage
2a entries `0x0A4&01`, `0x0A4&20`, `0x0A4&40` and
`0x0EC&01/20/40`, the stage 2b entries `0x148&0F`, `0x150&03`, `0x154&0F`
(values) and `0x150&04`, `0x150&08` (bitfields), the stage 2c bitfields
`0x0A6&01`, `0x0A9&1E`, `0x19A&01` and `0x19A&06`, the stage 2d story bitfields
`0x19A&40` (Melchior's hut), `0x1A3&02` (Heckran Cave entered),
`0x1AE&01/02/04/10/20/80` (Heckran Cave ambushes) and `0x1F0&01` (the vortex
after Heckran), the stage 3a entries
`0x0E1&02` (Spekkio's grant done, a story bitfield) and `0x1E0&7F` (magic
access, a story value observed at `00` and `47`, which only the tech plan
writes), the stage 2e story bitfields `0x199&80`, `0x19C&20` and `0x1A2&01`
(the Medina arrival), the stage 3b Factory and End of Time arrival entries
`0x058&05` (a story value: Factory entered `04`, Robo's console `01`),
`0x05C&20` (the B1 hatch), `0x0A8&40` (Gaspar's first talk) and `0x1D0&01/02`
(the password and the Power Core), and the story counter `0x000` as a value
entry observed at `0x33`, `0x34`, `0x37`, `0x3C`, `0x4C`, `0x4D`, `0x4E`,
`0x51`, `0x57` and `0x5A`. `0x0A4&04` and `0x0EC&04` are held; chest 31
(`0x004&80`), the Factory Crane Room console `0x058&20`, the inn tuple
`0x166..0x16C` and the two ambush bits no native save holds, `0x1AE&08` and
`0x1AE&40`, and Robo's Spekkio talk `0x0E2&01` stay nominated, as do the Factory
chests, which only the retired stage 3b arrive hop carried (change S3). The Factory
map-init toggles `0x058&18` and Crane Room toggles `0x05C&0F` are scene bytes,
never written, and a crane code `0x058&40` is unlisted. Events `0x1EC` (last battle lost) and `0x1EE`
(battle-result scratch) are not part of the story record: they are read as 0,
never compared and never written. Since change S2
([stage 2d plan](../research/story-stage2d-plan.md#event-0x14c-the-proto-dome-portal-counter))
the same holds for `0x14C`, the Proto Dome Portal touch counter: the template
keeps its own count, which only changes how many more touches its one-time
Power Tab needs.
The verdicts only describe what the retired story profiles would have accepted;
the campaign profiles do not consult the table, and the `delta` verdict applies no
stage scope, so an Arris Dome change reads `admissible`.

Every profile writes a sidecar only when the conversion captures restorable values
or replaces an older sidecar. Its version 2 `story` object holds the output's story
record (the ancestor), the source's full record (the origin), the origin's
settled-slot hash and the writing `profile_id`. The hash covers the whole slot
except save count and timer, plus SNES `0x5AD` and the DS in-slot checksum, timer
mirror and battle RNG index `0xD57`.

Known limitation for all profiles: ancestor sidecars are not emitted on every
write. A conversion with no restorable captures writes no sidecar, so it leaves no
ancestor. Its return trip then reports only the join, and the delta stays
`no_ancestor`.

## Retired story history and crossing profiles

<a id="experimental-story-history-stage-1a"></a><a id="experimental-story-crossing-stages-2a-and-2b"></a><a id="stage-2b-robos-join"></a><a id="exact-tata-counter-return"></a><a id="stage-2d-window-medina-to-zombor"></a><a id="stage-3a-spekkios-grant-at-the-end-of-time"></a><a id="stage-2e-from-the-end-of-time-to-medina"></a><a id="stage-3b-from-robos-join-to-the-end-of-time"></a>
The `chrono_trigger.ds.story_history_experimental`,
`chrono_trigger.snes.story_history_experimental`,
`chrono_trigger.ds.story_crossing_experimental` and
`chrono_trigger.snes.story_crossing_experimental` profiles were retired on October 17,
2026, together with their stage 1a to 3b windows, the exact Tata counter return and the
separate summit and Hero Medal returns. The CLI now rejects those profile IDs. Use the
campaign profiles `chrono_trigger.ds.campaign` and `chrono_trigger.snes.campaign`, the
defaults, instead
([ownership](../overview/mapping-matrix.md#experimental-campaign-story)). They carry the
source's whole story state from a world or save-point save, need no story sidecar, and
convert every input the retired profiles were validated on
(`tests/games/chrono_trigger/test_campaign_legacy_cases.py`). They pass the corpus
differential and load smoke; M11–M23 also cover targeted gameplay, reviews and
hardening. Play results are in `data/playthrough_results.json`.

Sidecars written by the retired profiles still load: their entries restore as usual and
their story record feeds only the report's `delta`. The retired profiles' gameplay records
remain in the [evidence guide](evidence-guide.md), and their transport manifests are
archived under `data/archive/`, where `release_check` no longer reruns them.

## Offline inventory fixture validation

The module runner converts fixtures in memory and writes a JSON report:

```sh
uv run python -m saveconv.games.chrono_trigger.transport_validation \
  local-data/runtime-probe/inventory-cases.json \
  --output local-data/runtime-probe/inventory-validation.report.json
```

The manifest path above is a placeholder. Its JSON object has `version: 1` and a
nonempty `cases` array. Each case supplies `id`, `direction` (`snes-to-ds` or
`ds-to-snes`), `profile`, `source`, `template`, and `expected_ordinary_counts`.
Both fixture objects contain `path`, lowercase SHA-256 `sha256`, and a one-based
`slot`. Paths resolve from the working directory. Expected counts use decimal
SNES item IDs as string keys, for example `{"189": 20, "199": 2}`; omit absent
items and all keys.

Optional case fields are validated strictly and checked against the decoded
output. `expected_first_two_characters` lists Crono's and Marle's
`learned_count`, `single_mask`, `total_tp` and `next_tech_tp`.
`expected_dual_group0` is the first dual-tech mask's transported `0xE0` bits.
`expected_household` gives the output's events `53`, `5D`, `5E` and `5F` as an
object with exactly those keys. `expected_output_sha256` is the lowercase
SHA-256 of the whole output file; record it only after checking the output's
protected regions independently, because it fingerprints every written byte.
A manifest may also carry a top-level `output_revisions` list. It records when
and why pinned outputs changed, with the previous hashes. It is provenance only:
neither the checker nor `release_check` reads or validates it.

On September 30, 2026 the DS tech-list registry write changed 22 SNES → DS
transport outputs, only by added registry bits plus the slot checksum. The 12
pinned cases were repinned and their `output_revisions` list the added bits.
These 10 changed cases have no pinned hash, so the manifests record no change:
`native-snes-post-cyclone-to-ds`, `native-snes-equipped-post-cyclone-to-ds` and
`native-snes-equipped-post-aura-to-ds` (early-party learning);
`native-snes-equipped-pre-aura-to-ds`, `played-snes-cyclone-return-to-ds` and
`played-snes-aura-return-to-ds` (early-party runtime);
`future-arrival-native-snes-to-ds`; `household-snes-food200-to-ds-precat` and
`household-snes-won-cat-to-ds-precat`; and `marle-growth-played-snes-return-to-ds`.
Played saves made from the earlier outputs remain historical evidence.
`strength_contract` names a `character`, and records `source_baseline`,
`template_baseline`, `source_item_quantity` and `template_item_quantity` for the
permanent strength baseline and Power Tab count. Both inputs must match it, and
the output must carry the source values. `sidecar` is a `{path, sha256}`
restoration sidecar; the case binds and applies it as `--sidecar-in` does, reports
its binding and per-entry restorations, and fails if it does not bind.
`ancestry` is provenance: its `direct_case` must name an opposite-direction case in the same manifest; the
optional `kind`, `source_kind`, `source_reload_case` and `endpoint` strings are
copied into the report unverified.

The runner checks fixture hashes, selected checksum, output size, changes only
at declared write/checksum bytes, exact expected ordinary counts and any optional
expectations above. Its exit
status is nonzero on failure. It creates no converted save files and does not
establish gameplay, item effects, or successful normal save/reload behavior.
Keep raw fixtures under ignored `local-data/` paths.

## Release-qualification summary

One command reruns every frozen `data/*_transport_cases.json` manifest through
the transport checker and every `data/*_reload_cases.json` manifest through the
[offline reload checker](runtime-reload-validation.md):

```sh
uv run python -m saveconv.games.chrono_trigger.release_check \
  --local-data /path/to/checkout/local-data \
  --output local-data/reports/release-check.json
```

Manifest payload paths start with `local-data/`; `--local-data` (default
`local-data`) replaces that prefix, so a worktree or clean clone can point at
another checkout's ignored payloads. `--data` defaults to `data`. The summary
lists each manifest as `pass`, `fail` or `unavailable` with per-case statuses and
totals. A case whose save or capture is absent is `unavailable`, not a failure;
`complete` is true only when every case ran and passed. `unchecked_case_fields`
names recorded case fields the checker does not read at all. Manifests of
retired profiles live in `data/archive/` and are not rerun;
`provenance_case_fields` names fields, such as `ancestry`, that are only
link-checked and copied into the checker report. The exit status is nonzero only on
failures. Like the underlying checkers, a pass reproduces byte comparisons only;
see the [release scenario catalog](release-scenarios.md) for what each manifest
supports.

## Byte-diff interpretation

For the current safe write set, the expected pattern is:
- target-slot owned bytes change
- target-slot checksum changes
- non-target raw bytes stay unchanged
- `.dsv` footer/wrapper bytes stay stable unless the output artifact actually changes format

If a no-op owned-field conversion produces changed bytes outside that pattern, treat it as a regression.

## Research commands

These commands inspect saves without changing them. `snapshot-ds-raw` writes a
JSON inspection file next to the input unless `--out` is supplied:

```bash
ct-convert inspect-ds-raw local-data/saves/chrono-trigger-ds/example.sav
ct-convert snapshot-ds-raw local-data/saves/chrono-trigger-ds/example.sav
ct-convert compare-ds-raw before.sav after.sav
ct-convert summarize-ds-compare-reports local-data/**/*.compare.json
ct-convert index-fixture-corpus local-data/saves
```

To check a save before converting it, `inspect-ds-raw` and `inspect-snes-raw` show
each live slot's `story` and `inventory`. `story` gives the story counter, the map, whether it
is a world or field save, New Game+, who has joined, the active and reserve party, and
whether the campaign profile accepts the slot as a source (`campaign_source`, with
`campaign_problems` explaining a refusal). `inventory` lists shared items in SNES item IDs
on both platforms, so two inspections compare directly. It lists key items and DS-only
items in the platform's own IDs, plus any bag entry the converter would refuse. Empty and
checksum-invalid slots show `null` for both.

Treat `exploration` output as heuristic research support, not a stable semantic contract.
The corrected DS status subset, including MP and accuracy/evasion, appears in
`slots[].characters`, including total EXP, remaining EXP, growth baselines,
and base/effective max HP. Unmapped character bytes remain exploratory.
Confirmed DS timer seconds appear in `slots[].progress.timer`, and the
corroborated DS map/packed-position fields now appear in
`slots[].progress.world` and `slots[].progress.position` for checksum-valid
slots. `slots[].exploration.progress_candidates` still carries the raw timer
mirror, map, position, and era candidate report for research workflows.

For saved `compare-ds-raw` output, the most useful current exploration fields
are:
- `exploration.experiment_assessment.change_profile`: quick fixture-shape hint:
  `diagnostic_only`, `no_op_baseline`, `movement_bundle`,
  `progression_hotspot_probe`, `single_value_probe`, or `contaminated`
  `progression_hotspot_probe` is the narrow case: one confirmed progress value
  plus unknown slot-byte movement. Broader progress diffs still stay
  `contaminated`.
- `slot_changes[*].watch_window_hits`: which CT-012 hotspot windows the changed
  unknown ranges touched
- `slot_changes[*].status_candidate_family_hits`: whether the changed unknown
  ranges overlap the current CT-011 candidate families
- `summarize-ds-compare-reports ...`: rolls those two hit types up across a
  saved compare corpus

Treat those fields as triage aids for controlled fixtures and ROM-guided
follow-up, not as proof that a candidate byte family is write-owned.

## Developer quality gate

Before trusting a local change, the repo standard is:

```bash
uv run ruff check src tests docs
uv run basedpyright
uv run xenon --max-absolute C --max-modules B --max-average A src tests
uv run pytest -q
```

For focused local debugging, use:

```bash
uv run pytest --no-cov tests/core/test_resolution.py -k continuation
```

`--no-cov` avoids the repo-wide `100%` coverage gate during targeted iterations.
Run `uv run pytest -q` before closing work.

### Unusual DS return trips (M42)

Keep the restoration file when continuing on SNES. On a bound return to DS, its
captured DS-only item set replaces the destination template's set. Captured gear
you replaced during SNES play goes into the DS bag; your played loadout stays.
If there is no room, the report lists the piece as a loss. Without a bound file,
the destination's exclusive set stays instead. A different or older DS template
therefore cannot supply extra copies on a bound return.

Saves inside the Arena of the Ages, Lost Sanctum or Dimensional Vortex are
refused by campaign conversion. Leave the area, save on the world map or at
another save point, and convert that save. Stale return-location tuples do not
block a save made outside the area. Player-only profiles keep
the template location. The native DS clock caps at `99:59:00`, below SNES's
`99:59:59` limit. Campaign conversion refuses DS time above the SNES limit as
non-native; player-only profiles retain their reported clamp and sidecar return. The USA SNES naming symbols `/ ( ) = - + % #` now decode and encode;
choose the actual SNES region because these codes overlap Japanese kana.

History losses are grouped by region, with byte counts rather than raw history.
Without a bound return file, preserved-target notes count the inherited template
bag item types/pieces and equipped pieces; capacity losses appear separately.
The existing `sidecar.input` reports a considered file's binding outcome and
`sidecar.restorations` lists per-value outcomes. A renamed save still requires
`--sidecar-in` when the companion filename no longer matches; an absent input
must not be read as proof that no restoration file is needed.

## Player preferences

The campaign and keep-destination-story profiles carry battle/message speed,
Active/Wait, menu and battle cursor memory, and window background from the
source. Check the options screen on first load. Button assignments, battle-gauge
layout and platform-only settings stay with the destination and are listed in the
JSON plan/report. Keep custom controls set as you prefer on each platform.
Restoration files do not override the destination's current platform-only choices.
[Validation and limits](m46-options-validation.md).


Unusual technique data within the game's eight-tech bounds is carried as saved,
with a warning naming the character. DS bag ordering may change on a return trip;
item membership and quantities are preserved by the restoration file.

Technique data that could make the game read past its technique list is refused.

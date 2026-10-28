# Steam CLI wiring — M41-CLI

October 27, 2026. **Bounded experimental CLI; no gates widened.**
[Derived evidence](../../data/steam_cli.json) records code/input hashes, commands,
checks and exclusions. Private test outputs/logs remain in main-checkout
`local-data/runtime-probe/pending-20261025/m41-cli/`. No Steam/game/emulator ran.

`ds-to-steam` and `steam-to-ds` call the existing public experimental directions
and sidecar policy. The user's build-11890051 executable is required, including
for dry runs, and its pinned SHA-256 is enforced before cipher derivation. Keys
stay in memory. Both directions are registered; no browser or direct SNES/Steam
path was added. SNES travel uses two steps with a real DS template. Current
first-cycle admission is `03–21`, `27/2D/2E/33/34/37/3C/4C/4D/4E/5D/6C`, plus
all existing kind/local/name/item/stat/party/vehicle gates. Late/NG+/Arena gates
remain with their owners; admission does not establish every native consumer.

**Outputs and companions.** Manual slots use the serializer mapping: 1/2 →
`save_00/01.bin`, 4 → `save_20.bin`; `save_03.bin` is excluded Resume. File inputs
must match their selected filename. Folder outputs preserve every other regular
file, including meta/common/Resume/account marker, byte-for-byte; links/nested
folders and missing meta/common refuse. Common/default indices and timestamps
are not edited. The operator must explicitly Load the selected manual slot.
Outputs/reports/sidecars are fresh, with alias/tree guards, staged byte writes,
exclusive publication, rollback and retained-path diagnostics on cleanup failure.
Sidecars stay beside folder outputs, outside the folder. Dry runs validate the
same conversion/capture and write only an optional report. Gate refusals exit 2.

**Restoration qualification.** Generated tests cover exact and played returns in
both directions, discovered/explicit inputs, all sidecar modes, wrong-slot and
malformed refusals, DS slot 3, Steam manual 4/20, DS wrappers and unselected-byte
preservation. After exact recovery the next sidecar is explicitly **exact-only**.
A generated reproducer retains the original DS timer mirror at `21E8/21E9=0/0`,
while an ordinary Steam→DS export refreshes it to `81/0D`; the existing
`capture_played_return` therefore refuses that recovered output as an unreproducible
baseline. The CLI uses the valid exact snapshot contract and reports its limit;
it does not invent a played baseline or edit experimental internals.

**Private replay.** The pinned real executable, retained M38C native Steam rewrite
and `04_homecoming` archive each pass four real CLI writes: DS→Steam→DS restores
the whole original DS file; Steam→DS→Steam restores the original encrypted file.
These are offline byte comparisons, not fresh native-load or natural paired T1
proof. All outputs remain private. Generated tests inject a public cipher; no
executable is needed for their coverage. The installed local wheel exposes both
commands and refuses an unknown executable with a structured report.

T0 and release results are recorded in the JSON. The frozen release checker
remains **1,040 cases**, excluding Steam; its completeness describes only that
existing catalog. No Steam cases were added to imply native qualification.
The [operator guide](operator-guide.md#experimental-steam-cli) carries backups,
Windows/Proton/Deck paths, existing-slot import, explicit loading and recovery,
following [Cloud research](../research/steam-cloud-import.md). Online sync,
new-slot creation, native Windows/Deck, gameplay and Cloud conflict/recovery
were not exercised. M40/M41 closure, independent review and gate changes remain
the lead's decisions. Nothing was pushed, tagged, published or deployed.

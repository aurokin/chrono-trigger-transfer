# Static browser page

Supported conversions are SNES/Super Famicom ↔ DS only. Steam modules are
experimental research, with no browser path or registered conversion profile.

The page runs the shipping `saveconv` wheel locally with Pyodide. The UI calls
`window.SaveEngine.load(onProgress)`, `inspect({bytes, filename, snesVersion, role})`, and
`convert({source, destination, sidecar, keepDestinationStory, unlockNewGamePlus})`.
Input and output bytes are `Uint8Array`s. Python's corresponding API is
`saveconv.web.inspect(raw, filename, snesVersion="usa", role="source")` and `convert(source, destination, ...)`;
its download artifacts use JSON-serializable integer byte arrays.

## Conversion and file handling

`src/saveconv/web.py` uses the existing adapters and `slot_summary` for inspection.
Conversions call the shipping CLI inside a fresh temporary directory, including
its campaign defaults, compatible policy, sidecar binding, writer refusals,
DeSmuME wrapper preservation, and JSON report. This keeps the converter's byte
behavior in one place. The browser's Python filesystem lives in WebAssembly
memory; temporary input and output files are removed after each call. The inputs
are never modified. Only the selected destination slot is converted, plus the
explicitly requested title unlock and its DS settings checksum when applicable.

`keepDestinationStory: true` selects `chrono_trigger.{platform}.default` instead
of the campaign profile. The destination's basename supplies the download name:
`<stem>-continued<extension>`. A report and any restoration sidecar are returned
as separate downloads. Report paths describe the temporary virtual filesystem,
not the player's host filesystem. Reports can contain character names and save
state; treat downloaded reports as personal data.

A browser cannot discover neighboring files on the player's disk. Select a
restoration sidecar explicitly for a return trip. It receives exactly the CLI's
`--sidecar-in` behavior: unreadable or mismatched sidecars refuse conversion;
there is no silent fallback. Without an uploaded sidecar, nothing is discovered.
Keep a returned `<output filename>.saveconv.sidecar.json` beside the save for the
next trip. The browser unwraps a DeSmuME `.dsv` source before passing its raw DS
bytes to the CLI, giving the same output as a raw `.sav` source. A `.dsv`
destination retains its wrapper.

Inspection always returns three numbered slots. Empty and invalid slots have
unknown display values (`null`). An invalid slot may simply never have been saved;
inspection does not diagnose damage. Custom character names come from the adapters
and use NFKC normalization for display only; stored names are unchanged.
`campaignSource` is the existing story/inventory admission summary; conversion
still validates all player values and the chosen destination. `keepStorySource`
admits readable, populated, checksum-valid slots under the default profiles,
which do not impose campaign story-position restrictions; destination-dependent
player constraints are checked at conversion. Off-save-point
field saves have `location: null` and an admission problem. Chapter names are
`null`: `data/campaign_progression_map.json` explicitly does not establish a
runtime chapter lookup. `finishedGame` means evidence of a previous clear in
that slot (New Game+ cycle bit, or DS clear count); `false` cannot establish that
the player has never finished the game. The independent file-level title gate is
reported separately. `unlockNewGamePlus: true` passes `--unlock-new-game-plus` to
the CLI. `summary.newGamePlus` reports `requested`, `applied` and `reason` from
the title-unlock issues and file writes. `applied` means this conversion wrote
the unlock: an already unlocked destination reports `false` with that reason.
Without completion proof, conversion still succeeds and reports
`applied: false`, reason `the source shows no completed game; converted without
the unlock`, with a warning. A false option leaves the file's title gate alone.
`summary.sidecarHolds` describes the report's actual
sidecar captures, and is empty when no restoration file was written. It names only
captured history regions, items, equipment, names and clamped values. Warnings
pair a plain-language `text` with the original technical `detail`; informational
campaign scope statements are omitted from the warning list.

### Per-slot version check

Every inspection slot includes `versionCheck: {ok, problems, detail, signals}`. On a readable,
populated, checksum-valid slot, `ok` is a boolean, `problems` is a list of
plain-language name-encoding clues, and `detail` is the original adapter warning
text (newline-separated if there is more than one), or `null` when there are no
clues. The check covers **all seven character names and the Epoch**, including
characters outside the active party. It uses the selected SNES codec (`usa` or
`japan`) or the shared supported DS text decoder. Empty and invalid slots return
`{ok: null, problems: [], detail: null, signals: []}` because their names were not checked.

`ok: true` means the names decode in that text format; it does not establish the
game's region. The USA and Japanese SNES tables overlap: the Japanese name
`いロノ` reads as plausible Latin `N!a` under USA. Other names can still make that
slot's check fail. The page can compare both explicit readings and use
`versionCheck.problems` for its proactive version hint. These clues do not change
`campaignSource`, `keepStorySource`, or conversion admission.

### Structured version signals

The page can identify version clues without parsing any message. Each signal is
JSON data with these fields:

```json
{
  "kind": "version",
  "role": "destination",
  "platform": "snes",
  "chosenVersion": "usa",
  "suggestedVersion": "japan",
  "slot": 1,
  "reason": "name_encoding"
}
```

- `role` is `source` or `destination`. Inspection accepts an optional `role`
  argument (default `source`); the page should supply its file card's role.
- `platform` is `snes` or `ds`; `slot` is one-based. A file-level invalid
  inspection version has `slot: null` because no slot was selected.
- `chosenVersion` is the explicit choice, or `usa` for an assumed SNES choice.
  DS inspection has no version choice and reports `null`; conversion uses the
  DS file's supplied `version`, or `null` if omitted.
- `suggestedVersion` is `usa`, `japan`, or `null`. A SNES name clue suggests the
  alternate codec only when **all eight names decode** under it. This is a text
  compatibility clue, not proof of cartridge region. DS clues, invalid choices,
  USA assumptions, and names unreadable in both SNES codecs give `null`.
- `reason` is `name_encoding`, `assumed_version`, or `invalid_choice`.

Inspection exposes name clues in each slot's `versionCheck.signals` array;
readable names and unchecked slots have an empty array. The existing `ok`,
`problems`, and `detail` fields retain their text meanings. Conversion returns
`versionSignals` on successes and refusals. It lists selected-file clues in source
then destination order, including an omitted SNES choice's USA assumption. Each
version warning in `summary.warnings` also carries the signal fields directly
beside its existing `text` and `detail`. Non-version warnings retain their shape.

Conversion refusals retain `{ok: false, error, detail}`. A version refusal also
carries the primary signal fields **directly on the result** (as well as in
`versionSignals`), so the page can use `kind`, `role`, `slot`, and
`suggestedVersion` for its fix button. Unreadable source names take precedence
unless the SNES destination name guard caused the refusal; that refusal identifies
the destination. Concrete slot, checksum, story, wrapper, and restoration
file errors retain their existing messages and have no top-level `kind`, even
when `versionSignals` contains an independent clue. Invalid explicit conversion
choices return `reason: "invalid_choice"` and identify the supplied file/slot.
Use the structured fields for behavior and the text fields for display.

An unreadable USA-selected Japanese SNES source or destination receives: “The
names in this save look like they are from the Japanese Super Famicom version.
Choose 'Japan · Super Famicom' for this file and try again.” An unreadable DS
source has a DS-specific message asking for a supported in-game save. If neither
SNES codec reads every name, there is no suggested version; the message asks the
player to check the version and save again.

DS → SNES now **refuses an unreadable selected destination name block**, for
campaign and keep-story profiles, dry runs and writes, including sidecar returns.
The guard is in the shared reverse planner, so CLI and browser enforce the same
rule. The CLI names `--snes-version japan` or `usa` when the alternate decoder
fits, otherwise asks the player to check either choice and save again. A source
name warning under a profile that can preserve it, or a DS destination warning,
can still accompany a successful conversion.

WE4's pinned Snes9x reproduction used the independent M36 `kana-opening.srm` as
the Japanese destination. Early USA and Japanese DS sources converted with USA
selected wrote Latin name bytes that rendered as unrelated kana on the Japanese
ROM (Crono decoded as `ツをンわン`). Selecting Japan preserved the intended Japanese
names. Native and converted load/save/fresh-reload checks matched all ten captured
regions; this does not establish unrelated gameplay behavior. Evidence, commands,
screenshots and frozen saves remain under ignored
`local-data/runtime-probe/web-20261025/engine4/` (`runtime-results.json` and
`pre-guard-conversions.json`). The shared byte layout and valid checksums did not
prevent the wrong lettering. A correctly decoded name block still cannot prove
region: overlapping glyphs and renamed parties remain ambiguous.

### Transferred summary keys

`summary.transferred` lists report field groups that received explicit writes,
plus `story` for a campaign conversion. It describes groups, not a promise that
every value in a group transferred; review `losses`, `warnings`, and restoration
details too. The exhaustive keys for the browser's campaign/default profiles,
including sidecar returns, are:

| Key | Suggested page label | Meaning |
|---|---|---|
| `names` | Character and Epoch names | Name writes supported by the chosen text format or restored from the sidecar. |
| `resources` | Gold and save count | Gold and save count; campaign writes can also include Silver Points and cat food. |
| `party` | Party | Active party order; campaign conversions also carry roster and availability. |
| `characters` | Character stats and equipment | Levels, experience, HP, MP, technique points, derived stats and equipment. |
| `inventory` | Items | Shared inventory and campaign key items; eligible DS-only items can return from the sidecar. |
| `progress` | Play time and location | Play time, plus campaign story/location/vehicle writes and eligible restored progress. |
| `techs` | Learned techniques | Technique counts, single/double/triple technique masks and magic access. |
| `ds_history` | Restored DS history | DS-only history restored from a bound restoration file, and campaign cycle state. |
| `story` | Story and location | Added for a campaign profile; absent when keeping the destination's story. |

The report orders `names`, `resources`, `party`, `characters`, `inventory`, and
`progress` first when present, then remaining groups alphabetically; the browser
appends `story`. `title_unlock` is deliberately excluded from this list and
reported through `summary.newGamePlus` instead. Group keys are preserved from the
shipping report so the page can supply its own labels.

## Runtime and privacy

`web/engine.js` pins [Pyodide 314.0.7](https://pyodide.org/en/stable/project/changelog.html#version-314-0-7)
(Python 3.14) using the [official CDN distribution](https://pyodide.org/en/stable/usage/quickstart.html).
Its entry script is fetched with a checked-in SHA-384 Subresource Integrity value,
CORS and omitted credentials. A module worker imports a temporary Blob URL of
those exact verified bytes and immediately revokes the URL. Supporting runtime files and micropip come from the
same pinned CDN directory. The wheel is fetched from a relative same-origin URL,
checked against the build manifest's SHA-256, and installed from those verified
bytes with micropip's `deps=False`. No dependency resolution contacts PyPI.
The manifest digest detects mismatched deployment assets; it is not an independent
signature against a compromised host. SRI protects the entry script; the browser
also trusts the pinned CDN for the supporting runtime files.

The engine makes no upload, analytics, or save-data requests. The CDN receives
ordinary runtime asset requests (including network metadata), never save bytes.
After loading, inspection and conversion use only local memory. This is not a
complete offline app: a first load needs the runtime CDN; browser caching alone
is not a durable offline guarantee. Self-hosting the pinned Pyodide distribution
and changing `runtimeURL` and its verified integrity value would remove the CDN
request. No service worker is installed.

The runtime loads, inspects and converts in a module Web Worker. The page sends
cloned input buffers, preserving its uploaded originals, and receives transferred
output buffers. Request IDs keep concurrent results paired with their callers.
This keeps the page responsive during WebAssembly initialization and conversion;
it does not reduce the runtime's memory footprint. Worker failures reject pending
requests, and initialization can be retried with a fresh worker.
`load()` shares concurrent initialization, reports runtime/package/ready progress,
and permits a retry after loading fails. Python proxy objects are released after
each operation.

## Build and preview

From the repository checkout with `uv` installed:

```sh
uv run python scripts/build_web.py
uv run python -m http.server 8000 --bind 127.0.0.1 --directory dist-web
```

Open `http://localhost:8000/`. Use HTTP localhost or HTTPS: wheel integrity checks
use the browser's secure-context Web Crypto API. The build runs `uv build --wheel`,
replaces only generated `dist-web/`, copies `web/` except the development-only
`DESIGN.md` (including `help.html` when present), adds the wheel, and writes
`manifest.json` with its filename and SHA-256. `dist-web/` is ignored by git.
Building needs both the UI files and `engine.js`. Keep private fixtures outside
`web/` and `dist-web/`.
No ROM or save data belongs in the distribution.

The assets are relocatable under a subdirectory (including a GitHub Pages project
path): the engine resolves its manifest and wheel beside its own script. Serve
`.whl`, `.wasm`, `.mjs`, `.zip`, and `.json` assets normally; the runtime CDN handles
its own CORS headers. No server-side Python, API endpoint, database, or
cross-origin isolation headers are required. Hosts with a restrictive Content
Security Policy must allow same-origin module workers (`worker-src 'self'`), the
verified Blob module (`script-src blob:`), the pinned CDN's runtime scripts and
fetches, and WebAssembly compilation (`wasm-unsafe-eval`). Module Web Workers are
required; unsupported browsers report a loading failure.

## Hosting

Any HTTPS static host can serve the contents of `dist-web/`, including GitHub
Pages, an existing web server, or an object-storage static website behind HTTPS.
For GitHub Pages, publish the directory contents as the selected Pages artifact
or branch contents using the site's normal release process. Do not publish the
repository root: it contains development material and ignored private data.
Deploy the manifest and wheel together with the matching page assets. This build
script performs no upload or deployment. Hosting, tagging, and release publishing
remain separate operator actions.

## Verification

Run the normal T0 checks and `tests/test_web.py`. The web tests cover synthetic
inputs without private data and native early/middle/final corpus samples when
available. They exercise both directions, selected slots, wrapper handling,
explicit sidecar restoration, refusal paths, and CLI output-byte parity.
A browser verification must load the assembled wheel, inspect real corpus saves,
convert both directions, and compare downloaded bytes against independent CLI
outputs. Python tests alone do not verify the JavaScript/Python buffer bridge,
CDN loading, or downloads. Runtime load time and heap measurements depend on the
browser, network, cache state, and device; JavaScript heap alone excludes much of
WebAssembly memory. The private engine report records the measured environment
and evidence without distributing saves.

The [October 25 browser QA](web-page-qa-validation.md) records 89 cases and 68
CLI byte comparisons across Firefox/WebKit flows, emulated iPhone 15/Pixel 7
profiles, drag/drop, refusal recovery and accessibility checks. Its three page
findings (error cause, stale announcer and button contrast) were fixed in design
round 6 (`85b1c44`). The QA measurements precede that fix. Physical devices, the
Safari app and spoken screen-reader output remain untested.

## Current hosting (Vercel)

Since October 25, 2026 the page is served by Vercel as the static project
`chrono-trigger-save-transport` (production URL
<https://chrono-trigger-save-transport.vercel.app>). There is no build step on Vercel:
the deploy uploads the assembled site. To redeploy from a checkout:

```sh
uv run python scripts/build_web.py
rsync -a --delete --exclude .vercel dist-web/ ~/workspace/chrono-trigger-save-transport-deploy/
cd ~/workspace/chrono-trigger-save-transport-deploy
with-secret vercel -- vercel deploy          # preview (behind Vercel login)
with-secret vercel -- vercel deploy --prod   # production, after review
```

The deploy folder lives outside any git repository (`~/workspace/chrono-trigger-save-transport-deploy`,
holding the Vercel project link `.vercel/`), so Vercel cannot link the repository again.
The project must stay **disconnected from Git**: deploying from a folder inside this
repository made Vercel link the GitHub repo, and the next push built the repository
root (no `index.html`), which took over production with a 404 on October 25. Fixed with
`vercel git disconnect` and `vercel promote` of the good deployment; deploy only the
assembled directory with the CLI.

The live site was checked in headless Chromium, Firefox and WebKit (Safari's engine):
both directions convert with CLI-identical bytes and the browser sends no uploads (only
GET requests).
The Vercel token is read through the owner's secret wrapper; it is never stored in the
repository.

## Version-field contract

The Python API accepts `SelectedFile.version` (`usa|japan` for SNES;
`usa|europe|japan` for a forward DS destination). Inspection accepts
`snesVersion="japan"`. Omitting the SNES choice assumes USA with a visible warning.
The worker forwards nested conversion version fields and the inspection request's
`snesVersion` (default `usa`) and `role` (default `source`). The page's per-file version controls supply these
values; SNES saves cannot reliably identify their own version. Inspection's
`versionCheck` checks the selected reading over all eight names. Python tests
cover API/CLI byte parity and both version-declared native corpora. Design files
and deployments are owned separately from this engine contract.

# Static browser page

The page runs the shipping `saveconv` wheel locally with Pyodide. The UI calls
`window.SaveEngine.load(onProgress)`, `inspect({bytes, filename})`, and
`convert({source, destination, sidecar, keepDestinationStory, unlockNewGamePlus})`.
Input and output bytes are `Uint8Array`s. Python's corresponding API is
`saveconv.web.inspect(raw, filename)` and `convert(source, destination, ...)`;
its download artifacts use JSON-serializable integer byte arrays.

## Conversion and file handling

`src/saveconv/web.py` uses the existing adapters and `slot_summary` for inspection.
Conversions call the shipping CLI inside a fresh temporary directory, including
its campaign defaults, compatible policy, sidecar binding, writer refusals,
DeSmuME wrapper preservation, and JSON report. This keeps the converter's byte
behavior in one place. The browser's Python filesystem lives in WebAssembly
memory; temporary input and output files are removed after each call. The inputs
are never modified. Only the selected destination slot is converted.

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
next trip. A DS source must be raw `.sav`, as with the CLI; a `.dsv` destination
is supported and retains its wrapper. Export a `.dsv` source as raw first.

Inspection always returns three numbered slots. Empty and invalid slots have
unknown display values (`null`). Custom character names come from the adapters.
`campaignSource` is the existing story/inventory admission summary; conversion
still validates all player values and the chosen destination. Off-save-point
field saves have `location: null` and an admission problem. Chapter names are
`null`: `data/campaign_progression_map.json` explicitly does not establish a
runtime chapter lookup. `finishedGame` means evidence of a previous clear in
that slot (New Game+ cycle bit, or DS clear count); `false` cannot establish that
the player has never finished the game. The independent file-level title gate is
reported separately. `unlockNewGamePlus` is accepted but currently returns
`{requested, applied: false, reason: "not available in this build"}`; no title byte
is changed by this build.

## Runtime and privacy

`web/engine.js` pins [Pyodide 314.0.7](https://pyodide.org/en/stable/project/changelog.html#version-314-0-7)
(Python 3.14) using the [official CDN distribution](https://pyodide.org/en/stable/usage/quickstart.html).
Its entry script has a checked-in SHA-384 Subresource Integrity value and
`crossorigin="anonymous"`. Supporting runtime files and micropip come from the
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

The runtime currently executes on the page's main thread. Loading is asynchronous;
a conversion can briefly pause the UI. This is adequate for the measured save
sizes, but a future worker bridge would improve responsiveness on slower devices.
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
replaces only generated `dist-web/`, copies `web/`, adds the wheel, and writes
`manifest.json` with its filename and SHA-256. `dist-web/` is ignored by git.
Building needs both the UI files and `engine.js`; the engine development branch
alone contains no index page. Keep private fixtures outside `web/` and `dist-web/`.
No ROM or save data belongs in the distribution.

The assets are relocatable under a subdirectory (including a GitHub Pages project
path): the engine resolves its manifest and wheel beside its own script. Serve
`.whl`, `.wasm`, `.mjs`, `.zip`, and `.json` assets normally; the runtime CDN handles
its own CORS headers. No server-side Python, API endpoint, database, or
cross-origin isolation headers are required. Hosts with a restrictive Content
Security Policy must allow the pinned CDN's runtime scripts and fetches, and
WebAssembly compilation (`wasm-unsafe-eval`).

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

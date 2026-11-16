# Browser engine API validation — November 15, 2026

The [API reference](web-page.md) is the designer's standalone contract. The built
engine passed 28 direct Chromium API cases, independently of the old page UI.
[JSON evidence](../../data/browser_engine_api_validation.json) records each check,
output/restoration SHA-256, runtime asset sizes, script hashes and limitations.

The replay built `dist-web/` with `uv run python scripts/build_web.py`, served it
on localhost port 8781, and loaded `engine.js` on a minimal page containing only
that script. Playwright passed corpus bytes over its local debugging connection;
the page made only GET requests. There were no browser console/page errors.
Every produced save **and restoration file** matched a separately invoked CLI
byte for byte. Shared result text matched too, including uploaded restoration
filenames. Preview has no save/restoration bytes; its sentences were checked
against CLI preview output. Report artifacts intentionally retain debug detail.

Cases: native forward/reverse, both of the owner’s personal saves
(`owner_snes_s1`, `owner_ds_s1`) in both directions, preview in both directions, keep-destination-story,
Japanese SFC, kana destination choice/refusal and USA DS name retention, New Game+
offer/unlock, late DS export, and bound returns to both platforms using their restoration files.
Twelve browser refusal kinds were exercised: DS-only area, damaged bag, restoration
file, invalid/empty slot, same platform, save record, version, save point, story
position, techniques and wrapper. Off-save-point, beyond-corpus and technique
inputs are labelled mutations of native saves, not gameplay evidence. The native
corpus lacks natural examples of these cases. The API reference separately shows
CLI-only refusals and a generic fallback using an invalid browser option.

Chromium 153.0.8010.12 on macOS arm64 initialized in 1,891 / 1,789 / 1,758 ms
(median 1,789 ms) in three fresh browser contexts on this machine/network. These
are local measurements, not a slow-device or cold-network guarantee. The proof
run initialized in 1,867 ms. Decoded unique HTTP asset bodies total about 14.0 MB,
including the 383,026-byte wheel and 9,598,218-byte WebAssembly runtime. This is
uncompressed body size, not compressed network transfer size; the JSON lists
individual assets. There is no offline-first cache/service worker.

The proof found and fixed: empty implicit-version slots raising `IndexError`;
restoration uploads being renamed in shared summaries; wrapper diagnostics being
lost during inspection; generic errors keeping an `error:` prefix; and unsupported
story positions leaking a retired profile instruction instead of the shared
story-position refusal. A faulthandler trace also caught `damaged_bag_count`'s
regex taking over three seconds on unrelated long admission diagnostics (one run
exceeded 44 seconds). It now skips the regex when the required bag-error marker
is absent. Minimal changes outside engine-owned files were necessary: two lines
in CLI finalization expose the internal preview envelope (public CLI preview
still writes nothing), and shared refusal classification/regex fixes keep both
surfaces consistent. No conversion planners or release freezes changed.

Reproduce privately from the assigned checkout with the owner's existing data:
set `SAVECONV_LOCAL_DATA` to the main checkout's `local-data`; scratch is
`local-data/runtime-probe/audit-20261115/api-doc/` there. Run `uv run python
<scratch>/prepare.py`, build the site, and serve `dist-web` on 8781. Copy `<scratch>/api-proof.html` into `dist-web/`. Run `node <scratch>/browser.mjs`; exit 0 means every status,
refusal, byte and text comparison passed and no console error/non-GET occurred.
`measure-load.mjs`, `examples.py` and `evidence.py` regenerate measurements and
curated output. The scripts use the preinstalled lead Playwright/Chromium tools;
original lead tools were not edited. Private inputs prevent a public standalone
replay; no saves, binaries or raw-byte examples are committed.

Final acceptance: **T0 exit 0**, 4,278 passed / 5 skipped with private data;
2,885 passed / 1,398 skipped without; 100% statement/branch coverage in both runs.
The unchanged release check passed **944/944**, `passed` and `complete` true.
Firefox, Safari, mobile devices, screen readers, new gameplay, durable offline
startup and live deployment were not verified. Existing page design files were
untouched and remain incompatible until the designer rebuilds them.

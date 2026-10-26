# Steam outer container (M37, October 25, 2026)

October 26 follow-up: [native controls](steam-native-validation.md) pass offline
launch, native resource/slot controls, an existing-slot no-op and one bounded HP
load/save/fresh-reload case. The October 25 findings below retain their original
scope; broader Steam acceptance remains open.

**Part A complete; native controls pending herb availability.** This experimental
module grants no Steam payload writes and has no CLI/converter integration.
Owner authorization allows runtime derivation from their executable; cipher tables
and seed remain private and are never packaged, represented or logged by the module.
Machine-readable evidence: [record](../../data/steam_container_validation.json).

`adapters/steam_container.py` accepts only executable SHA-256 `8fe9d75e…`
(Steam build 11890051, [asset identity](../../data/version_assets.json)). Unknown
builds are refused before extraction. It derives the cipher schedule in memory,
reverses the outer chained transform, and retains the eight-byte header exactly.
Strict framed parsing validates the little-endian logical-length footer, bounds
and alignment length. The varying alignment bytes remain opaque and are preserved;
they are not established checksum-free padding. Same-length edits can retain them.

All **44 archived slots plus meta** reproduce their recorded transformed bytes and
round-trip exactly in both directions. Slot logical length is 7,882 (localized X12:
7,889); meta is 447. All **46 files**, including common, reproduce the unframed
transform and ciphertext exactly. **common is unverified:** its 34-byte body has a
two-byte untouched tail and fails strict framing. Explicit unframed methods provide
only the reversible reference transform; they do not claim valid plaintext.
Tests use generated public input without the executable, plus optional private
archive checks. No private cipher bytes appear in tests, fixtures or snapshots.

T0: ruff, basedpyright and xenon pass. Private pytest: **4,080 passed, 5 skipped**;
without private data: **2,817 passed, 1,268 skipped**. Both have **100% line/branch
coverage** and exit 0. Release check: **1,040 pass, 0 fail, 0 unavailable, complete**.
Five private skips are three excluded noncampaign sources and two absent historical
legacy files. These checks establish container behavior, not native game loading.

Herb's executable matches the pinned hash. Its Proton user tree contained zero
regular files and no app-613830 Steam userdata save existed. The whole user tree was
backed up on herb and copied locally before the sole launch attempt. Installed
spectacle/ydotool worked without package installation or display/KDE changes.
Steam refused launch because another Steam session was playing Control Ultimate
Edition; the prompt was canceled, no game started, and the owned input daemon stopped.
The owner then explicitly suspended Steam launches. **Chrono Trigger Cloud remains
off** (originally on); restore when the lead permits Steam UI work. No saves changed.
Screenshots, backup, prepared harness, pending plan and detailed report are under
`local-data/runtime-probe/versions-20261025/m37/`.

Unverified: native first save/change/second slot, exact native save-folder path,
meta/common changes, native round-trip load, bounded edit acceptance/repair, and
all gameplay. M37 remains open. M38 needs these controls plus proof of gold/time
encoding, variable-length names, metadata indexing and common/global semantics;
framing plausibility alone cannot grant payload write ownership.

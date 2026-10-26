# 1.0.0

Released October 26, 2026 (tag `v1.0.0`; prepared from October 24). The wheel and
source archive are attached to the GitHub release; no package index upload.

## Scope

Chrono Trigger Save Transport continues the shared SNES ↔ Nintendo DS campaign
in both directions. The default campaign profiles transfer story, location,
party, characters, techniques, equipment, resources and shared inventory from a
world-map or save-point save through counter `D6`, including New Game+ playthrough
state. Each conversion patches one populated slot of the user's destination
template and preserves other slots, unowned bytes and file-level settings by default.
Restoration sidecars retain supported values that the other platform cannot hold.

The optional `--unlock-new-game-plus` flag enables the destination title's New
Game+ entry when the source file's valid title gate or selected slot's completion
events prove a clear. It writes the file-level gate outside the selected slot,
plus the DS settings checksum, and reports the proof and explicit file write.
Without proof it warns and converts without the unlock; already unlocked gates stay unchanged.
[Operating details](implementation/operator-guide.md#optional-title-new-game-unlock).

A browser page offers the same conversion without installing anything: the tested
wheel runs inside the browser (Pyodide), so save files never leave the computer. Its
outputs are byte-identical to the CLI's in both directions, on a return trip with a
restoration file, from a `.dsv` source, with the title unlock and with the destination's
story kept (headless Chromium); the live site also converts identically in headless
Firefox and WebKit. It is hosted at <https://chrono-trigger-save-transport.vercel.app>.
Firefox/WebKit flows and emulated iPhone 15/Pixel 7 profiles were checked in the
[browser QA](implementation/web-page-qa-validation.md). Physical mobile devices,
the Safari app itself and spoken screen-reader output remain untested.
[Architecture and hosting](implementation/web-page.md).

Python 3.13+ is required. The wheel has no runtime dependencies and contains the
runtime JSON tables. The source archive also contains tests, schemas, curated
evidence, documentation and the current milestone/task records they reference. Neither artifact contains saves, ROMs, emulator
states, local tools or the `local-data/` tree. The software is licensed under
the [MIT license](../LICENSE). Steam container and payload modules are experimental
research only: no registered profile, CLI/browser conversion or native acceptance
evidence is available. Steam is outside the supported 1.0.0 release scope.

## Declared versions

The evidence covers Chrono Trigger (USA/Japan) for SNES/Super Famicom and Chrono Trigger (USA/Europe)
(En,Fr) and Chrono Trigger (Japan) (En,Ja) for DS. [M32 validation](implementation/european-ds-validation.md) adds
EU native early/mid/late, New Game+ and French saves, cross-loads and gameplay.
[M33 validation](implementation/japanese-ds-validation.md) adds Japanese DS ROM span
comparison, native English/Japanese saves, bidirectional continuation and kana/kanji
name restoration. [M36 validation](implementation/japanese-sfc-validation.md) adds
Japanese SFC ROM span/table comparison, a native corpus with recorded ancestry,
cross-loads and bidirectional continuation. Choose `--snes-version usa|japan`;
omission assumes USA with a warning. Japanese SFC non-ASCII names keep USA/EU DS
target names with reported losses and exact sidecar restoration. Explicit
`--ds-version japan` enables representable kana/kanji transfer to Japanese DS.
The browser exposes per-file version controls and a one-click suggested-version
fix for unreadable SNES names, driven by structured engine signals.
The DS codec reads the full 16-byte name field and native French accents and Japanese script; names
SNES cannot represent use a reported destination fallback and restoration file. Exact ROM SHA-256 identities are in
[declared_versions.json](../data/declared_versions.json); the converter itself
reads save bytes, not ROMs, and does not detect the game's region or revision.
Other regions, re-releases, revisions, ROM hacks and emulators remain unverified.
Selected-input name encoding clues now produce a `Version check:` warning on
CLI stderr, in JSON reports and in the browser summary. It names the source or
destination and the affected fields without claiming a proven region. It blocks
only one case: a DS → SNES destination whose names cannot be read in the chosen
`--snes-version`, since the wrong version garbles names in the game. Unsupported custom names or edited data can also trigger it.
Compatible-looking names cannot authenticate a supported save; some
other versions write indistinguishable names and container markers.

Qualified runtime evidence used RetroArch 1.22.2 (September 27, 2026 build),
melonDS DS 1.2.0, and Snes9x 1.63 `fae2fea`, with exact hashes in that record.
Raw SNES `.srm` and DS `.sav` saves are supported; DeSmuME `.dsv` is accepted
as a forward template. Extract validated raw bytes before a reverse conversion
([recipe](implementation/operator-guide.md#return-from-a-dsv-save)).

## Validation

All [M1–M36 milestones](../plans/project-completion.md) are closed. Evidence
includes native paired-save differential comparisons across the campaign;
automated boot, load, control, normal save and fresh reload; owned-state round
trips; targeted play of story consumers, endings, New Game+ and DS-only content;
independent adversarial reviews; and fixes with regression tests. The twelve
native first-cycle DS late-game targets through `D6` are paired. All ten M18
converted late-game routes passed, and its late-pair smoke passed 26/26.

The release gate requires lint, type and complexity checks plus 100% branch
coverage with and without private data. The frozen offline release check reproduces 1,040
passes, zero failures and zero unavailable cases, including 98 frozen campaign
cases. These comparisons establish the recorded byte invariants; they do not
replay gameplay. The release's packaging and installation checks are recorded
in the [RC audit](implementation/rc-audit-validation.md), separately from historical gameplay evidence.

Detailed evidence: [campaign differential](implementation/campaign-differential-validation.md),
[M18 late play](implementation/m18-late-play-validation.md),
[hardening](implementation/hardening-validation.md),
[scenario catalog](implementation/release-scenarios.md), and
[play results](../data/playthrough_results.json).

## Known limitations and remaining checks

- Only world-map and save-point campaign sources are supported. Unknown or
  unrepresentable state may be preserved, reported as loss or refused according
  to the profile and policy; inspect the conversion report.
- DS-only content cannot run on SNES. Keep the restoration sidecar with the save
  for a return to DS. Restoration follows lineage, cycle and played-value rules;
  it is not a substitute for original backups.
- The attract sequence after a soft reset can differ from a finished file's;
  its cause is not isolated. A converted SNES New Game+ start with event `0x060=00`
  plays on DS through the opening to Manolia Cathedral's save point with every
  other event equal to a native run.
- M18 routes #5, #6, #7 and #9 have matched-party native replay checkpoints,
  including the Time Egg award on #7. Full-route native replays through Ocean
  Palace/confiscation, Blackbird/Magus and Death Peak/revival remain unverified;
  continuations required predicate synchronization
  ([record](implementation/m18-full-replay-validation.md)). The two observed
  differences trace to the native controls' own history (a different confiscated
  gear owner; full item stacks in a shop), reproduced and reversed with byte
  controls, not to the converter ([divergences](implementation/m18-divergence-validation.md)).
- Battle dodge does not use the stored Third Eye evade on either platform: both
  rebuild evade in battle (ROM traces). Sampled with Crono at level 67 against
  three Hetakes, 100 attacks per group: 93 dodges on native and converted DS, 93 on
  a SNES control and 94 on DS → SNES output, around the ROM-derived 88.3%
  ([record](implementation/third-eye-dodge-validation.md)). Other characters,
  enemies and the stat caps were not sampled. A stored derived stat that the
  source's own menu would not reproduce is carried as stored; a DS battle reads stored
  max HP and defense. Every native corpus save is consistent, so this concerns edited
  or unusual saves only.
- Windows, Linux and macOS ran the installed-package tests on the release
  candidate at `f8c1db8` (manual GitHub workflow, Oct 25); this is not a rerun of
  every later commit. Windows skips the POSIX-only
  emulator harness tests; no Windows emulator play was run.
- Reports include absolute file paths. Filesystem power-loss durability,
  interruption inside a rename and concurrent writers remain unverified;
  [recovery guidance](implementation/operator-guide.md#recover-after-an-interrupted-write)
  explains how to retain and compare artifacts after interruption.

These gaps come from [the handoff](../plans/handoff.md) and
[hardening_validation.json](../data/hardening_validation.json). They remain
unverified rather than implied by passing byte checks.

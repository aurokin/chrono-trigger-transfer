# Changelog

## 1.1.0 — October 28, 2026

- Add bounded `ds-to-steam` and `steam-to-ds` CLI commands using the
  owner's hash-pinned build 11890051 executable to derive the cipher in memory.
  Admit bounded early/sampled saves, qualified worlds through D6, Ocean Palace C3,
  the idle Blackbird CF cell, NG+ and Arena training under the documented gates. No Steam
  support is added to the browser; 1.0.0 artifacts retain their original scope.
- Create fresh encrypted slot files or template-folder copies, preserving
  `meta.bin`, `common.bin`, Resume and other slots. Add dry runs, JSON gate reports,
  guarded return sidecars, and Windows/Proton/Steam Deck import/recovery guidance.
  Default-slot selection and Cloud state are preserved; no installer is added.
- Refuse outputs/reports inside recognizable Steam save roots even in single-file
  mode; check prospective sidecar collisions on dry runs. Check the original DS
  template's story/vehicle admission before reverse writes and require printable
  ASCII names of at most six characters in both directions.

- Preserve restored Arena consumables when capturing the next played-return
  sidecar, and ignore automatically discovered SNES/DS sidecars on the Steam hop.
  Explicit wrong-pair sidecars still refuse; all other binding checks remain.
- Qualify offline Linux/Proton continuation, save/fresh reload and played returns,
  including bounded completed-source New Game+ and the two-step SNES route.
  Online Cloud reconciliation and native Windows/Steam Deck import remain unverified.
- Simplify Steam internals with unchanged recorded outputs and retain persistent
  experimental profile IDs for report/sidecar compatibility.
- The DeSmuME truncated-payload fix, Windows test portability fixes and browser QA
  fixes preceded `v1.0.0` and are retained here, rather than new 1.1.0 changes.

## 1.0.0 — October 26, 2026

- Add Japanese Super Famicom support with explicit SNES version selection, a
  ROM-derived kana codec, same-language Japanese DS transfer, and reported name
  fallback with exact sidecar returns for USA/EU DS. Omitted SNES version assumes
  USA with a warning. Native corpus and runtime evidence are in M36.

- Continue the shared Chrono Trigger campaign between SNES and Nintendo DS in
  either direction, from world-map and save-point saves through the final battle
  (`D6`), including a New Game+ playthrough. Patch one selected destination slot;
  preserve the other slots and unowned bytes.
- Transfer story, location, party, characters, techniques, equipment, resources
  and shared inventory. Keep restorable platform-only values in a JSON sidecar
  for the return trip. Optional profiles retain the destination's story.
- Add the optional `--unlock-new-game-plus` title unlock in both directions and
  automatic forward conversion, gated by source completion proof. It owns only
  the target file title byte and required DS settings checksum; default behavior
  stays byte-identical.
- Add a browser page (`web/`, built by `scripts/build_web.py`) that runs the same
  wheel in the browser with Pyodide: no install, and save files never leave the
  computer. Outputs match the CLI byte for byte.
- Warn on selected source or destination names outside the validated text
  formats, on CLI stderr, in JSON reports and in browser summaries. Refuse a
  DS → SNES destination whose names cannot be read in the chosen `--snes-version`;
  suggest the alternate version when all eight names decode there. Browser file
  controls offer the version choice and use structured signals for the fix.
  Region remains
  unconfirmed; other regions, re-releases, revisions and ROM hacks are unverified.
- Add European DS support from ROM comparison and native corpus/load/play evidence.
  Decode the full 16-byte DS name record and French accents. Preserve a SNES name
  that cannot represent the DS original, report it, and restore the exact name on return.
- Add Japanese DS support from relocated ROM evidence and bilingual native continuation.
  Japanese names keep the USA SNES template spelling with a reported loss and return
  exactly through the sidecar.
- Supported evidence: Chrono Trigger (USA/Japan) on SNES/Super Famicom, Chrono Trigger (USA/Europe)
  (En,Fr) and Chrono Trigger (Japan) (En,Ja) on DS, with raw battery saves; DeSmuME `.dsv` is a forward template
  format. See [declared versions](data/declared_versions.json) for exact hashes
  and qualified emulator versions.
- Complete milestones M1–M36, including Linux/macOS/Windows installed-package CI:
  corpus differential comparisons, load/save/fresh
  reload checks, targeted gameplay through endings and DS-only return trips,
  independent reviews and hardening. The frozen offline release check records
  1,040 passes, zero failures and zero unavailable cases. These byte comparisons
  do not establish every possible gameplay route; see
  [release notes](docs/release-notes-1.0.0.md) for remaining limits.
- Add the MIT license, distribution contents restricted to source and curated
  material, and a CLI version sourced from installed package metadata.
- Keep Steam container and payload work experimental and unsupported: no Steam
  CLI/browser conversion, registered profile or native acceptance evidence.

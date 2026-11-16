# M47 — one command and shared player results

November 15, 2026. Final DOCS validation uses merged master `1eadb78` in an
isolated worktree, without conversion-code changes. [Machine record](../../data/m47_shape_validation.json)
contains the full old/new surface map, enumerated kinds, changed freeze hashes
and offsets, final command transcripts, sweep hashes and earlier stage proofs.
The separately owned engine API/Pyodide bridge and M49 page are outside this pass.

The player surface is now `ct-convert SOURCE DESTINATION [options]`, with detected
SNES/DS or bounded DS/Steam direction. Old directional/convert subcommands,
policy/decision/interactive flags, wrapper-input overrides and preview JSON writes
are removed. Research commands live in `saveconv.research_cli`. `--preview`,
`--report`, `--restoration-file`, `--no-restoration-file` and
`<output>.restoration.json` replace the old surface; legacy restoration names
remain readable. `--out-format` remains for real raw/DeSmuME output choices.
One builder supplies CLI text, root JSON results and browser player wording;
root `output` is metadata and browser bytes are `outputArtifact`.

Keep-destination-story now replaces ordinary quantities exactly both ways,
including consumed items; destination keys and story remain. Exactly five
`default_profile_transport_cases.json` freezes intentionally changed:

- `default-ds-to-snes-lucca-native`
- `default-snes-to-ds-post-marle-native`
- `default-ds-to-snes-post-marle-native`
- `default-snes-to-ds-rescue-onto-pre-frog`
- `default-ds-to-snes-rescue-onto-pre-frog`

Changes are bag layout/order and required checksums only; every recorded
outside-bag/checksum offset list is empty. Destination key IDs/counts and DS
entry padding remain unchanged; SNES key positions now remain destination-owned.
These five cases already had source-equal ordinary counts, so their count
expectations did not change. Repeated-transfer tests cover the changed behavior.
Campaign freezes did not change.

The regenerated transcript matrix has **36 rows: 34 executed, two unavailable
natural examples**, plus eight README/guide commands. It covers both defaults,
preview, overwrite refusal/force, return files found/missing/renamed candidates,
Japanese SFC, kana policy, keep-story, title unlock, native DS-only-area/damaged
bag/empty/invalid/wrong-file/version refusals, strict loss, both Steam directions
with the owner's pinned executable, and both direct SNES/Steam refusals. There
are 32 real reports. Three additional corpus-derived wrapper commands passed:
raw-to-DSV, direct DSV-to-SNES return and DSV-destination continuation. No natural unreadable-name or off-save-point source exists
in this corpus; synthetic tests cover those guards. It does not claim a real
corpus example for every enumerated refusal kind.

Real short examples (filenames are copies of corpus saves; full output in JSON):

```text
$ ct-convert snes.srm ds.sav
Continuing your SNES save on DS.
Wrote ds-continued.sav (raw DS save).
$ ct-convert ds.sav snes.srm
Continuing your DS save on SNES.
Wrote snes-continued.srm (SNES save).
$ ct-convert ds-continued.sav snes.srm --out returned.srm
Restoration file used: ds-continued.sav.restoration.json; 1 value restored.
```

Final full-corpus sweep: **212 entries, 130 SNES and 79 DS conversions, three
known malformed `gamefaqs18394` bags refused**. Parsed JSON is exactly equal to
`sweep-before.json`, including all per-slot results and 895 unowned residual
candidates. Bound returns have no checked story, character/tech/party, gold,
bag-content/order or shared-options mismatch. This is a campaign sweep;
keep-story behavior is qualified separately by its freezes/tests.
The regenerated sweep SHA-256 is
`8f2551c066fbbbcead79f1c0efd35c5698b0a85413fb895873030b1f812b011e`.

Final release output: `passed=True complete=True: 944 cases pass, 0 fail, 0 unavailable`.
No new freezes were changed in DOCS. The README/player guide, AGENTS, INDEX,
status, mapping reference and 1.2.0 checklist now describe the merged command.
Maintainer diagnostics and fixture-runner contracts moved into the mapping
reference; historical evidence keeps its original command names.

Findings: `--preview --report` writes no JSON (now explicit in the guide).
The exact immediate Steam return says `Moved: no values.` when the original DS
template already equals the returning state; conversion exits 0. The earlier
SHAPE restoration-file sentence differed from merged master; final transcripts
use the actual current wording. Read-only `gh release view v1.1.0` found wheel
and sdist only, **no checksum asset**; the checklist adds checksums prospectively.
Remote-changing release/CI instructions were help-validated, never executed.

The documentation wheel/sdist built; an isolated installed-wheel help check passed.
Final artifact and tracked-tree leak scans exited 0. A preliminary compressed-sdist
email-pattern match had no flagged expanded member; the final build scans clean.
T0 exited **0** (`/tmp/docs-t0.txt`): **4,271 passed / 5 skipped** with private
data, **2,878 passed / 1,398 skipped** without; both 100% coverage. Lint, types
and complexity passed. Full check metadata is in the machine record. Offline checks do not prove gameplay: no new emulator,
real-hardware, browser, Cloud or Windows/Deck acceptance was performed here.
M43 continuous playthroughs and M40 remain open; M49 replaces the incompatible
current page design. API-DOC/lead owns the separate built-engine/Pyodide proof.

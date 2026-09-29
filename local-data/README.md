# Local Data

`local-data/` is for local-only artifacts. Save games, ROMs, emulator states,
Action Replay containers, extracted binary payloads, and converted save outputs
must stay out of git hosting.

Git boundary:

- never commit or stage raw saves, ROMs, emulator states, extracted ROM
  binaries, tool binaries, or cloned reference repos
- keep those payloads under ignored `local-data/` subtrees
- promote only safe metadata into git: hashes, sizes, source URLs, fixture
  manifests, schemas, curated notes, and non-infringing derived findings
- before staging, run `git status --short --ignored` and confirm binary payloads
  are still ignored as `!!`

Use this top-level layout:

```text
local-data/
  agent-ingest/   copied or normalized local evidence corpora
  references/     local external reference repos
  rom-analysis/   ROM extraction/decryption/probe output
  roms/           ROM images for local research only
  runtime-probe/  emulator runtime verification fixtures
  saves/          save-game fixtures and generated converted saves
  tools/          local binary tools and emulator downloads
```

For save files, organize by game/platform and then by provenance or experiment
family:

```text
local-data/saves/
  chrono-trigger-ds/
    public/
    controlled/
    generated/
  chrono-trigger-snes/
    public-archives/
    controlled/
    generated/
```

Inspect a local DS raw save with:

`uv run ct-convert inspect-ds-raw local-data/saves/chrono-trigger-ds/chrono-trigger-ds-raw-early-slot1.sav`

Write a sibling JSON snapshot with:

`uv run ct-convert snapshot-ds-raw local-data/saves/chrono-trigger-ds/chrono-trigger-ds-raw-early-slot1.sav`

Compare two local DS raw saves with:

`uv run ct-convert compare-ds-raw before.sav after.sav`

Inspect a local SNES raw save with:

`uv run ct-convert inspect-snes-raw local-data/saves/chrono-trigger-snes/example.srm`

Write a sibling SNES JSON snapshot with:

`uv run ct-convert snapshot-snes-raw local-data/saves/chrono-trigger-snes/example.srm`

Keep generated `.inspect.json` files next to the raw saves they describe.
If you want a saved compare artifact, redirect `compare-ds-raw` output to a sibling `.compare.json` file.
Treat inspection and comparison as file analysis. The JSON `exploration`
section is heuristic triage, not confirmed game semantics. Consult per-field
`confidence` and the current [mapping matrix](../docs/overview/mapping-matrix.md);
active party identities are now confirmed, while many opaque fields remain unknown.

Historical imported corpora live under `agent-ingest/`; reference clones live
under `references/`. Their local notes preserve intake history but do not override
tracked [fixture provenance](../docs/implementation/fixture-provenance.md),
[template contracts](../docs/implementation/template-catalog.md) or the
[current roadmap](../docs/overview/roadmap.md). A fresh checkout does not include
those payloads. Do not delete an original corpus on the strength of an old cleanup
note; preserve existing evidence and record ancestry for any new copy.

Public save archives and download pages should be treated as provenance sources first:
- record the origin URL and file hash before relying on a downloaded fixture
- keep any downloaded save files under `local-data/saves/` with sibling notes or manifests
- prefer promoting what a fixture proves into docs/tests over committing the raw file itself
- use `uv run ct-convert probe-fixture <path>` to capture size and SHA-256 before writing a manifest entry
- use `uv run ct-convert validate-fixture-manifest <manifest.json>` before treating a local fixture set as stable evidence
- keep `slot_summary` honest: the validator now checks it against the actual local file

The contents of the local artifact folders are ignored by git. The tracked
README and `.gitignore` files only preserve the intended directory layout.

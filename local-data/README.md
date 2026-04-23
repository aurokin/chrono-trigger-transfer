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
Treat these three commands as the stable comparison workflow.
Treat anything under the JSON `exploration` section, including `slot_state`,
as heuristic triage derived from checksum state, placeholder patterns,
and warnings, not as confirmed DS semantic fields.
Also read the paired `confidence` values in the inspection output: some decoded fields outside
`exploration`, especially DS party names, are still provisional and should not be treated as verified.
The `references/` folder is for local clones of external codebases we want to study in depth.
Current key reference mirrors include:
- `references/EpochEditor`
- `references/dsv2sav`
- `references/turtle-insect-ChronoTrigger`
- `references/mcred-chrono-trigger-save-editor`
Public DS save sample candidates are tracked in the research docs first:
- `docs/reference/research-summary.md`
Current local public SNES archive intake is tracked under:
- `local-data/saves/chrono-trigger-snes/public-archives/fixtures.manifest.json`
The copied Claude research corpus is now normalized under:
- `local-data/agent-ingest/claude-findings/`
Use that mirror, not the original ad hoc `claude-findings/` folder, as the local source of truth.
The ingest audit and local manifests there are the prerequisite to safely deleting the original folder.
The current archive disposition pass lives at:
- `local-data/agent-ingest/claude-findings/archive-usage-plan.md`
Use that note to distinguish active validation inputs from supporting-only or archival artifacts.
The current DS progression-template banding note lives at:
- `local-data/agent-ingest/claude-findings/ct-012-progression-bands.md`
Use that note when evaluating whether a DS template is a believable migration
anchor while story/event bytes remain preserve-target.
The current SNES regression shortlist inside that archive lives at:
- `local-data/agent-ingest/claude-findings/snes-regression-shortlist.md`
- `local-data/agent-ingest/claude-findings/saves/fixtures.snes.manifest.json`
Public save archives and download pages should be treated as provenance sources first:
- record the origin URL and file hash before relying on a downloaded fixture
- keep any downloaded save files under `local-data/saves/` with sibling notes or manifests
- prefer promoting what a fixture proves into docs/tests over committing the raw file itself
- use `uv run ct-convert probe-fixture <path>` to capture size and SHA-256 before writing a manifest entry
- use `uv run ct-convert validate-fixture-manifest <manifest.json>` before treating a local fixture set as stable evidence
- keep `slot_summary` honest: the validator now checks it against the actual local file

The contents of the local artifact folders are ignored by git. The tracked
README and `.gitignore` files only preserve the intended directory layout.

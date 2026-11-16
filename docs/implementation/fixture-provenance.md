# Fixture Provenance Workflow

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This workflow is for any local or public save file we want to rely on for:
- parser regression
- byte-preservation checks
- controlled exploration
- mapping and gameplay-validation work

Never commit raw save files. Keep them under ignored `local-data/` directories
and promote what they prove into docs, tests, and manifests.

## Stable Commands

Fingerprint one local fixture:

```bash
uv run python -m saveconv.research_cli probe-fixture local-data/saves/chrono-trigger-snes/example.srm
```

For DS candidates, this command is conservative: ambiguous cookie-terminated inputs are rejected
instead of being guessed as raw or wrapped.

Validate one fixture manifest against local files:

```bash
uv run python -m saveconv.research_cli validate-fixture-manifest local-data/saves/chrono-trigger-snes/fixtures.manifest.json
```

Inspect one raw SNES fixture directly:

```bash
uv run python -m saveconv.research_cli inspect-snes-raw local-data/saves/chrono-trigger-snes/example.srm
uv run python -m saveconv.research_cli snapshot-snes-raw local-data/saves/chrono-trigger-snes/example.srm
```

## Manifest Shape

The machine-readable contract is:
- [fixture-manifest.schema.json](../../schemas/fixture-manifest.schema.json)

An example shape lives at:
- [fixture_manifest_example.json](../../data/fixture_manifest_example.json)

Each fixture entry records:
- `fixture_id`
- local `path`
- claimed `format` and `wrapper`
- `size_bytes`
- `sha256`
- `origin.kind`, `origin.source_url`, and `origin.detail`
- `slot_summary`
  This is validated against the local file, not treated as free-form notes.
- `proves`
- `confidence`
- `usage`
- `notes`
- optional `experiment` metadata for controlled-pair work:
  `family`, `role`, and `focus_domains`

Use `experiment` only when the fixture belongs to a deliberate controlled
family. Current valid values are:
- `role`: `before`, `after`, or `reference`
- `focus_domains`: one or more of
  `names`, `resources`, `party`, `characters`, `inventory`, `progress`, or
  `diagnostic`

## Intake Steps

1. Download or capture the file into `local-data/saves/...`.
2. Run `probe-fixture` and record the returned `sha256`, `size_bytes`, and detected formats.
3. Add or update a sibling `fixtures.manifest.json`.
4. Run `validate-fixture-manifest` before relying on the fixture in tests or docs.
5. Promote the evidence:
   - update [research-summary.md](../reference/research-summary.md) if the source changes confidence
   - update the relevant domain report in the [evidence guide](evidence-guide.md) when the fixture proves something specific; preserve earlier reports' historical boundaries
   - add regression coverage only for facts the fixture actually confirms

For controlled pairs, also:
- assign both files the same `experiment.family`
- mark one file `before` and the other `after`
- keep `focus_domains` narrow enough that later compare summaries stay useful

## Confidence and Usage

Use `confidence` to describe how strong the evidence is:
- `high`: directly corroborates a parser/runtime rule we already trust
- `medium`: useful regression or controlled-fixture evidence, but not final proof
- `low`: exploration lead only

Use `usage` to separate:
- `regression`: safe to depend on for stable parser/preservation tests
- `exploration`: useful for research, but not strong enough to anchor a stable contract

## Existing corpus and new experiments

Public SNES raw `.srm` intake and DS archive analysis supplied the initial
regression corpus. The campaign work uses the sample corpus
(`data/sample_corpus.json`; see the [process](../../plans/process.md#sample-corpus)).
New native saves come from controlled actions, normal saves and fresh-process
reloads. More uncontrolled archive files alone do not establish new write ownership.

The current local seed set lives at:
- `local-data/saves/chrono-trigger-snes/public-archives/fixtures.manifest.json`

Imported working evidence belongs under ignored `local-data/agent-ingest/`.
Keep existing originals unless their owner explicitly authorizes removal.
The earlier imported corpus is indexed at:
- `local-data/agent-ingest/claude-findings/ingest-audit.md`
- `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json`
- `local-data/agent-ingest/claude-findings/saves/fixtures.snes.manifest.json`

Use a specific family ID for each new controlled experiment. The earlier
`progress-map-vs-story` method remains reusable; `status-mp` is a historical
discovery family, resolved by the later runtime mapping evidence.

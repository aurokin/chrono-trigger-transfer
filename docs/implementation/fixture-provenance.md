# Fixture Provenance Workflow

This workflow is for any local or public save file we want to rely on for:
- parser regression
- byte-preservation checks
- controlled exploration
- later DS mapping tickets

Do not commit raw save files into the repo by default. Keep them under `local-data/saves/`
and promote what they prove into docs, tests, and manifests.

## Stable Commands

Fingerprint one local fixture:

```bash
uv run ct-convert probe-fixture local-data/saves/chrono-trigger-snes/example.srm
```

For DS candidates, this command is conservative: ambiguous cookie-terminated inputs are rejected
instead of being guessed as raw or wrapped.

Validate one fixture manifest against local files:

```bash
uv run ct-convert validate-fixture-manifest local-data/saves/chrono-trigger-snes/fixtures.manifest.json
```

Inspect one raw SNES fixture directly:

```bash
uv run ct-convert inspect-snes-raw local-data/saves/chrono-trigger-snes/example.srm
uv run ct-convert snapshot-snes-raw local-data/saves/chrono-trigger-snes/example.srm
```

## Manifest Shape

The machine-readable contract is:
- [fixture-manifest.schema.json](/home/auro/code/chrono_trigger_transfer/schemas/fixture-manifest.schema.json)

An example shape lives at:
- [fixture_manifest_example.json](/home/auro/code/chrono_trigger_transfer/data/fixture_manifest_example.json)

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
   - update [research-summary.md](/home/auro/code/chrono_trigger_transfer/docs/reference/research-summary.md) if the source changes confidence
   - update [real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md) or [open-questions-and-experiments.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/open-questions-and-experiments.md) when the fixture proves something specific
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

## Current Direction

The first high-value use of this workflow is public SNES raw `.srm` intake.
That work is unblocked now and does not require widening the DS writer/planner ownership boundary.

The current local seed set lives at:
- `local-data/saves/chrono-trigger-snes/public-archives/fixtures.manifest.json`

Imported agent-working folders should be mirrored into `local-data/agent-ingest/`
before the originals are deleted. The Claude-derived corpus is the current example:
- `local-data/agent-ingest/claude-findings/ingest-audit.md`
- `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json`
- `local-data/agent-ingest/claude-findings/saves/fixtures.snes.manifest.json`

For DS controlled-fixture families, the current preferred experiment ids are:
- `progress-map-vs-story`
- `status-mp`

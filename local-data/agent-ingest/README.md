# Agent Ingest

Use this directory for copied, generated, or normalized local evidence corpora
that are too bulky or too provenance-sensitive to track directly.

Suggested layout:

```text
local-data/agent-ingest/
  claude-findings/
    saves/
    phase2-conversion/
    *.md
    *.json
```

Everything below this directory is ignored by default. Promote durable findings
into tracked `docs/`, `data/`, `schemas/`, or tests instead of committing the
raw local corpus.

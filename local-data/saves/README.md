# Saves

Put local save-game fixtures here.

Suggested layout:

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

Keep raw save files, emulator state files, Action Replay containers, extracted
binary payloads, and generated converted saves out of git. Track provenance,
hashes, manifests, and promoted conclusions in `docs/` or `data/` when they are
safe to publish.

Useful commands:

```bash
uv run ct-convert probe-fixture <path>
uv run ct-convert index-fixture-corpus local-data/saves
uv run ct-convert validate-fixture-manifest <manifest.json>
```

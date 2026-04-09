# Local Data

Put ROMs in `local-data/roms/` and save files in `local-data/saves/`.
Put cloned external reference repos in `local-data/references/`.
Organize save files by game and platform when they start to accumulate, for example
`local-data/saves/chrono-trigger-ds/chrono-trigger-ds-raw-early-slot1.sav`.
For repeated experiments, prefer a subdirectory per experiment family, for example
`local-data/saves/chrono-trigger-ds/party-order/`.
Inspect a local DS raw save with:
`uv run ct-convert inspect-ds-raw local-data/saves/chrono-trigger-ds/chrono-trigger-ds-raw-early-slot1.sav`
Write a sibling JSON snapshot with:
`uv run ct-convert snapshot-ds-raw local-data/saves/chrono-trigger-ds/chrono-trigger-ds-raw-early-slot1.sav`
Compare two local DS raw saves with:
`uv run ct-convert compare-ds-raw before.sav after.sav`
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
Public save archives and download pages should be treated as provenance sources first:
- record the origin URL and file hash before relying on a downloaded fixture
- keep any downloaded save files under `local-data/saves/` with sibling notes or manifests
- prefer promoting what a fixture proves into docs/tests over committing the raw file itself

The contents of those folders are ignored by Git.

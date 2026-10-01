# Restoration sidecar round trip

[Evidence guide](evidence-guide.md) · [Operator guide](operator-guide.md#restoration-sidecars) · [Round-trip invariants](roundtrip-invariants.md)

Status: played acceptance for one DS → SNES → DS loop, September 30, 2026. The
native DS post-Marle save kept its full-width names through a game-written SNES
save and back. The [validation record](../../data/sidecar_roundtrip_validation.json)
lists every path, hash and declared expectation.

## Route

Both hops used the public CLI with the cat/candy experimental profiles, slot 1 on
both platforms, `--on-lossy warn` and `--sidecar auto`. Before each step the
expected result was written down. Each step met its expectation.

| Step | Result |
|---|---|
| DS native → SNES | The SNES bytes equal the earlier production output. The sidecar has eight captures: seven character names (`Ｃｒｏｎｏ` → `Crono`, …) and the Epoch name. Its lineage records timer 4917, save count 11 and every character's EXP. |
| SNES play | Slot 1 loaded with all ten regions exact. The template's load cursor started on slot 3, so slot 1 was selected by hand. The world-menu save advanced the save count from 11 to 12, and a fresh reload was exact. The game-written save differs from the earlier game-written SNES control only in play time and checksum. |
| SNES → DS | The sidecar beside the game-written source was discovered and `applied`. All eight restorations are `restored`, with no new captures and no new sidecar. Compared with the earlier no-sidecar return, only names, the Epoch name, play time and checksum differ. Compared with native DS, names and the Epoch name are now identical. Save count, play time, one inventory entry compacted into an earlier position (as before) and the checksum still differ. |
| DS play | Boot identity passed with names exact. The only other differences were the eight known opaque character bytes. The menu shows the names. A replay of the earlier return route reached Leene Square, where Marle says "Well, Crono, are you ready to escort me home?". The names captured from RAM during that dialogue equal the native full-width bytes. Two normal saves were made, at 600 A.D. immediately and at the 1000 A.D. world (save counts 13 and 14), and each was reloaded in a fresh process. |

Both game-written DS saves hold names and the Epoch name byte-identical to the
native DS save. Each differs from the matching checkpoint of the
[no-sidecar return](cat-candy-transport-validation.md#ds--snes--ds-return--september-29-2026)
only in names, the Epoch name, play time and checksum. The replayed route
therefore stayed aligned.

## Stale sidecars and played values

Two offline controls, both dry runs, placed the same sidecar where discovery finds it:

- **Older save:** The native SNES template slot has timer 4177, below the exported
  4917. The sidecar was ignored with that reason, and nothing was restored.
- **Wrong slot:** The game-written save read as slot 2 did not match the exported
  slot 1, so the sidecar was ignored.

Neither game offers a cheap in-game rename at this point, so no played name change
was tested at runtime. Played-value precedence rests on
[`test_sidecar_roundtrip.py`](../../tests/games/chrono_trigger/directions/test_sidecar_roundtrip.py).

## Reload checks

The five [reload cases](../../data/sidecar_roundtrip_reload_cases.json) cover
both production outputs and the three game-written checkpoints. They take their
expected differences from reviewed cases at the same boundaries in
[`cat_candy_reload_cases.json`](../../data/cat_candy_reload_cases.json): none for
SNES, and the eight character-byte triples for DS. All five
[pass](../../data/sidecar_roundtrip_reload_validation.json).

```sh
uv run python -m saveconv.games.chrono_trigger.runtime_validation \
  data/sidecar_roundtrip_reload_cases.json --output local-data/sidecar-roundtrip-reload-report.json
```

## Schema version 2

Sidecars are now written as schema version 2. Version 2 adds a `story` object
holding three things:

- the story record as written to the exported slot (the ancestor);
- the conversion source's full story record (the origin);
- the origin's settled-slot hash.

A record is a set of named byte regions: events, locations, roster, joined mask,
keys and, on DS, the world copies and mode bytes. The settled-slot hash covers
the whole source slot except save count, timer and other re-save-only bytes.

Return trips use `story` only for the report-only
[story section](operator-guide.md#story-transport-report-stage-0). It computes
the delta against the ancestor and the fork check against the origin hash. Field
restoration is unchanged. A missing or malformed `story` never invalidates the
sidecar: its entries still bind and restore, and the report marks the delta
`unreadable`.

The played loop above used version 1 sidecars. Version 1 documents still load.
They bind and restore exactly as before and simply provide no story ancestor.
[`test_cli_sidecar.py`](../../tests/test_cli_sidecar.py) checks that a return
with a version 1 sidecar writes the same bytes and restorations as one with
version 2.

## Limits

- This is one save family, one slot pair and one direction order. SNES → DS → SNES
  sidecars and restoration of DS gold, save count and time were not played.
- The DS menu renders full-width and ASCII Latin names alike at this resolution,
  so byte comparisons, not screenshots, show which names are present.
- `rt replay --shot-range` counts from `--first`, not from the start of the log.
  The first dialogue screenshot request therefore produced none. The next stop
  captured the dialogue without repeating any input.

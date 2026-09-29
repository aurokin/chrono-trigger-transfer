# Runtime mapping corrections — 2026-09-21

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

> Follow-up [character fidelity validation](character-fidelity-validation.md)
> supersedes the EXP-preservation and max-HP-mirror interpretations below.
> This initial experiment remains preserved as failure evidence.

The results and test counts below describe this experiment's revision. Later
[rescue evidence](rescue-progression-evidence.md) also resolves inactive roster
IDs `80..86`; they are no longer generally unknown. Follow the character report
for present field ownership and the evidence guide for subsequent gameplay.

Normal cartridge-save loads exposed incorrect mappings that the synthetic tests
had reproduced rather than independently checked. This evidence supersedes the
earlier status-block, MP-search, and same-level EXP comparisons wherever those
analyses used the old DS level offset.

## Evidence and method

[The evidence manifest](../../data/runtime_mapping_validation.json) records
fixture and screenshot hashes plus the values observed in the game menus.
Payloads remain in ignored `local-data/runtime-probe/roundtrip-20260921/`.

- US DS ROM, RetroArch with melonDS DS 1.2.0; US SNES ROM with Snes9x 1.63.
- Ordinary cartridge-save loading, controller input, equipment menus, and an
  in-game save. No savestates, cheats, or RAM writes.
- Two independent saves: the early local slot and GameFAQs 22851 slot 2.
- An early equal HP/MP pair establishes values, but **does not establish
  current/max order**. The second save supplies unequal pairs.

The early menu shows Crono level 2, HP 83/83, MP 10/10, EXP 42, and 18 EXP to
the next level. The old parser called the MP value 10 the character's level.
The second save shows Ayla level 70, HP 250/999, MP 72/99, accuracy 59, and
evasion 67; Robo HP 993/999 and MP 94/98; Marle MP 93/99.

## Corrected fields

DS offsets below are relative to `slot + 0x045C + character_index * 0x60`.

| Field | Offset | Encoding | Previous error |
|---|---:|---|---|
| Maximum HP | `0x08` | u16le | Called current HP |
| Current HP | `0x0A` | u16le | Called maximum HP |
| Maximum MP | `0x0C` | u16le | Called level |
| Current MP | `0x0E` | u16le | Called level copy |
| Level | `0x19` | u8 | Actual byte was treated as base evasion |
| Base accuracy / evasion | `0x16 / 0x17` | u8 | Labeled unknown |
| Current accuracy / evasion | `0x48 / 0x49` | u8 | Labeled unknown |

The old current-accuracy/evasion offsets `0x4A / 0x4B` instead match displayed
magic defense and attack. Those bytes are preserved, not repurposed as stats.
The existing `0x10` maximum-HP mirror write remains a hypothesis retained from
the previous implementation; this pass did not independently vary that field.
Base/current stat pairs agree in Ayla's fixture; a base-only mutation was not
performed.

SNES corrections independently corroborated by the local EpochEditor and
mcred save-editor sources:

- Equipment order: helmet `+0x27`, armor `+0x28`, weapon `+0x29`, accessory
  `+0x2A`. The old parser rotated the first three categories.
- Maximum MP: u16le `+0x09`, previously mislabeled in the machine map.
- Party `0x80` is an empty position, including a leading gap. Other unknown
  bytes, including `0x81`, remain unknown.
- Name `0xFF` is a space; `0x00` terminates the name. The encoder's existing
  space mapping was not changed in this pass.

Regressions use literal, unequal field values rather than constructing every
fixture through the same offset constants being tested.

### SNES clock

The initial return save loaded successfully but displayed `01:98`. The old
timer decoder/encoder treated six bytes as binary sub-seconds, seconds, minutes,
and hours. The game instead uses frames, seconds, minute ones/tens, and hour
ones/tens, followed by an overflow flag at `+0x5E9`.

This is independently supported by
[dscotton/ct_disassembly](https://github.com/dscotton/ct_disassembly/tree/eeae27acdb6565e96d1d796a3d60792c250c0aa1):
the clock routine at `C2:85AE` uses counter limits `60,60,10,6,10,10`;
the drawing routine at `C2:F28D` saturates to `99:59` when the overflow flag is
set; the save table at `FF:FA7B` maps these SRAM bytes to WRAM `7E:0400`.
Those routine/table bytes were checked against the local US ROM.

A separate controlled save probe set the six counters to `00 38 04 03 02 01`.
The game showed `12:34` in its save selector and advanced to `12:35` during play.
Conversion now owns seven bytes, clears the overflow flag on write, and clamps
reverse times above `99:59:59` with an explicit loss. The original source slot's
actual time is `01:11:45`, not the old parser's `01:01:01`.

## Conversion experiment

The source was slot 2 of
`local-data/agent-ingest/claude-findings/saves/snes-additional/fantanime-ctsave01-kidnapping/chrono_trigger.srm`.
The destination template was slot 1 of
`local-data/saves/chrono-trigger-ds/chrono-trigger-ds-raw-early-slot1.sav`.

```sh
uv run ct-convert snes-to-ds \
  --snes local-data/agent-ingest/claude-findings/saves/snes-additional/fantanime-ctsave01-kidnapping/chrono_trigger.srm \
  --snes-slot 2 \
  --ds-template local-data/saves/chrono-trigger-ds/chrono-trigger-ds-raw-early-slot1.sav \
  --ds-slot 1 --target-profile chrono_trigger.ds.default \
  --out local-data/runtime-probe/roundtrip-20260921/converted.sav \
  --json-report local-data/runtime-probe/roundtrip-20260921/forward.report.json
```

The DS game accepted the output through its load menu and displayed the source
names, 1,220 gold, Crono level 6 / HP 135 / MP 18, and Lucca level 4 / HP 101 /
MP 18. The equipment screen also showed transferred equipment and the six
transferred current stats. An ordinary in-game save retained those fields and
incremented save count from 3 to 4. The emitted save reparsed with a valid
target-slot checksum.

The template's other two slots are erased and do not have valid checksums.
The game nevertheless accepts the populated first slot. The writer now checks
the selected target slot and preserves all other slots without rewriting their
checksums. Invalid selected slots are still rejected.

The game-written DS save was then converted back into SNES slot 2, using the
original SNES file as the return template:

```sh
uv run ct-convert ds-to-snes \
  --ds 'local-data/runtime-probe/roundtrip-20260921/saves/melonDS DS/ct-converted.srm' \
  --ds-slot 1 \
  --snes-template local-data/agent-ingest/claude-findings/saves/snes-additional/fantanime-ctsave01-kidnapping/chrono_trigger.srm \
  --snes-slot 2 --out local-data/runtime-probe/roundtrip-20260921/returned.srm \
  --json-report local-data/runtime-probe/roundtrip-20260921/reverse.report.json
```

Automated roundtrip tests now cover every SNES destination slot and check all
bytes outside explicit writes and the selected checksum. They exposed and
fixed a separate bug: the reverse planner previously hardcoded slot index 1,
even when a different destination was requested.

The returned file also loaded into the SNES world with Crono and Lucca, 1,220
gold, and save count 4. That first runtime pass exposed the clock defect above;
its artifacts are retained as failure evidence rather than silently replaced.

The corrected repeat uses `converted-fixed-time.sav`, the game-written
`saves/melonDS DS/ct-fixed.srm`, and `returned-fixed-time.srm`, with corresponding
`forward-fixed-time.report.json` and `reverse-fixed-time.report.json` reports in
the same experiment directory. The DS load menu shows `01:11`; its ordinary
in-game save advances the clock from 4,305 to 4,383 seconds and save count from
3 to 4. The return conversion preserves those 4,383 seconds (`01:13:03`), and
the SNES load menu confirms `01:13` and save count 4 in the selected second slot.
Loading that slot reaches the SNES overworld outside the Cathedral.

Final automated validation: 693 tests pass with 100% branch/statement coverage,
Ruff and basedpyright pass, and all 25 DS catalog entries validate. These checks
establish their stated invariants, not the untested gameplay behavior below.

## Failed fidelity check and next experiment

Loading and saving is not full gameplay equivalence. The converted Crono has
source level 6 but template EXP 42 and next-level distance 18. The SNES source
has EXP 440 and distance 180. DS attack / defense / magic defense remain
9 / 17 / 3, while the source's cached values are 23 / 34 / 10. The in-game
save does **not** automatically repair these mismatches.

The planner therefore warns explicitly about preserved EXP and combat state.
Do not describe this result as a faithful playable migration or a successful
full-state roundtrip. Reverse character/inventory transfer, learned techs,
story events, era, and location remain incomplete. A battle, level-up, and
story-event continuation of the converted save have not been validated.

Next, capture one controlled battle and level-up with before/after saves to
validate total EXP, next-level distance, tech progression, and combat caches
together. Previous claims that EXP varies wildly at the same level must be
re-evaluated using actual level `+0x19`; the old comparisons grouped by MP.

# Converted Gameplay Validation — 2026-09-21

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This historical experiment retains a manually prepared position fixture and
its qualified ancestry. Later [Cathedral validation](cathedral-checkpoint-validation.md)
and [cat/candy validation](cat-candy-transport-validation.md) cover production
profiles and normally saved routes. The claims below belong to the September 21
artifacts.

This experiment separates an observed source-game event from gameplay on a
converted save. Its result establishes a SNES Cathedral battle and
recruitment checkpoint, plus converted DS forest battles and a normal in-game
save. Later Cathedral testing uses a **manually prepared position fixture**;
that branch is distinct from uninterrupted converter-only gameplay. The fixture
won the Cathedral battle, advanced Lucca's learned-tech state, completed Frog's
recruitment, saved normally, and reloaded. Reverse conversion and a returned
SNES load then succeeded after correcting an unsupported fullwidth default name.
The returned SNES save also won a battle and advanced Lucca to level 5.
The final SNES normal world save also reloaded successfully in a fresh emulator
process. All stages of this bounded fixture trajectory are complete; this
trajectory does not prove general story transport or an uninterrupted
converter-only round trip.

Mapping evidence and implementation guards are documented in
[character fidelity validation](character-fidelity-validation.md). Acceptance
steps remain in the [implementation plan](implementation-plan.md).
The [machine-readable record](../../data/converted_gameplay_validation.json)
contains artifact hashes, conversion commands, observed values, and scope limits.

## Runtime versions

The frontend is RetroArch `1.22.2`, Git `00dc81041d`. The DS core is melonDS DS
`1.2.0`; both are recorded in `logs/converted-ds.log`. The SNES core is Snes9x
`1.63`, previously queried by the runtime operator through
`libretro_get_system_info`. These are the local probe's versions, not a claim
of compatibility with every emulator.

## Observed stages

| Stage | Result | Evidence boundary |
|---|---|---|
| Original SNES slot 2: Cathedral battle | Completed against four Nagaettes | Source-game behavior, not converted gameplay |
| Original SNES: Frog recruitment and world save | Completed through normal gameplay | Before/after SRAM comparison below |
| Converted DS load | Loaded; displayed levels `6 / 4`, HP `135 / 101`, MP `18 / 18` | Correct visible status at load; no battle or event conclusion |
| Converted DS equipment and tech menus | Crono level 6, HP 135, MP 18, attack 23, defense 34, EXP 440, next EXP 180; Cyclone, Wind Slash, and Fire Whirl visible | Menu observations, not proof of combat use or later learning |
| Converted DS battle | Won against three Roundillo Riders in Guardia Forest; Cyclone used | Battle and post-battle EXP/TP changes observed on converted state |
| Converted DS in-game save | Saved normally after two forest battles | Game-written save captured as `converted-after-forest.sav` |
| Forest-save continuation | Continued through the position fixture | Unmodified forest-save reload was not separately tested |
| Manually prepared Cathedral position fixture | Loaded outside Cathedral, then reached building-entry loading | Separate experimental branch; production converter did not write these coordinates |
| DS Cathedral battle on checkpoint fixture | Won; Lucca learned her second single tech | Read-only status and tech captures below |
| DS Cathedral recruitment completion and event save | Completed, normal world save captured | Matching bounded event delta; seven other cross-platform differences retained |
| Reload of game-written Cathedral save | Completed; Lucca's status and learned techs persisted | Screenshots below |
| First reverse attempt | Failed on DS fullwidth `Ｆｒｏｇ`, then corrected | Report records derived normalization to `Frog` |
| Reverse conversion and returned SNES load | Completed with matching visible status | Separately advanced SNES template; no story transfer claimed |
| Returned SNES battle and level-up | Won; Lucca level 4 → 5 | Screenshot and read-only character RAM confirm growth |
| Returned SNES normal save | Completed; post-level-up values persisted in SRAM | `returned-after-battle.srm` |
| Returned SNES reload | Completed normally in a fresh emulator process | Post-level-up values persisted; no savestate load |

## Source-side before/after evidence

Local payloads are ignored under
`local-data/runtime-probe/character-fidelity-20260921/`. SHA-256 values:

| File | SHA-256 |
|---|---|
| `story-snes-before.srm` | `d1c79c29342ad3328e25123356bf19385219a1865ae3ef5705ab22d2fdd03f1e` |
| `story-snes-after.srm` | `3228411f36abea0dcfc71905e4a0eb442927b2e21fed36bc14d5989330c809fa` |
| `converted-final.sav` at this checkpoint | `43176b5daf6786f7f406ae2cea338e25ad0630d02362fd1ceeded1c445e576cd` |
| `before.sav` DS template | `68d5349d1fa925a752c7dec0b481ea3c749dbb05bd3e137479f3a8e00fc1e66a` |
| `forward-final.report.json` | `3cf0da356a55663763702979defd2c07c5c8f1d26a7497142c675e7631adb417` |

## Forward conversion and loaded artifact

The source was the **before-event SNES save**, slot 2. The DS destination was
`before.sav`, slot 1, using the default profile:

```sh
probe=local-data/runtime-probe/character-fidelity-20260921
ct-convert snes-to-ds \
  --snes "$probe/story-snes-before.srm" --snes-slot 2 \
  --ds-template "$probe/before.sav" --ds-slot 1 \
  --target-profile chrono_trigger.ds.default \
  --out "$probe/converted-final.sav" \
  --json-report "$probe/forward-final.report.json"
```

`converted-final.sav` and the loaded `converted-tech.sav` were independently
compared and are byte-identical at this checkpoint. The runtime probe loaded
the converted save through `content/ct-converted.nds`.
Screenshots `screenshots/ct-converted-260921-101242.png` and
`screenshots/ct-converted-260921-101303.png` record the equipment/status and
tech-menu observations respectively. These are local evidence, not committed
payloads.

## Source checkpoint comparison

The following byte comparisons were independently reproduced from SNES slot 2:

- Within the 512-byte event buffer at slot `0x0603`, only relative offsets
  `0x000` and `0x1EE` changed: `0x12 → 0x15` and `0x51 → 0x0F`.
- The nine-byte roster at slot `0x0580` changed from
  `00 02 80 01 80 80 80 80 80` to `00 02 04 01 80 80 80 80 80`.
- Crono's total EXP changed `440 → 472`; remaining EXP changed `180 → 148`.

The runtime probe also recorded joined-mask `0xE0 → 0xE8`, consistent with
Frog joining. These observations identify a useful source checkpoint pair;
they do not prove which individual story flag caused each event or authorize
copying the entire event buffer to DS. The
[static evidence manifest](../../data/character_runtime_static_evidence.json)
binds the shared story counter on read, while broader story writes remain blocked.

## Converted DS battle

Screenshot `ct-converted-260921-101620.png` records Cyclone use, with Crono's
MP falling `18 → 16`; `ct-converted-260921-101644.png` records the battle ending.
These screenshots are under the local `screenshots/` directory. The read-only
RAM response `converted-after-battle-status.txt` and its 672-byte binary extract
contain seven character records. Comparing them with the converted input gives:

| Character | EXP | Remaining EXP | Total TP | Remaining TP |
|---|---|---|---|---|
| Crono | `440 → 455` | `180 → 165` | `152 → 158` | `0 → 0` |
| Lucca | `167 → 182` | `73 → 58` | `54 → 60` | `12 → 6` |

Those byte comparisons independently match the runtime observations. After a
second forest battle, a normal in-game save produced `converted-after-forest.sav`:

| Character | EXP | Remaining EXP | Total TP | Remaining TP |
|---|---:|---:|---:|---:|
| Crono | 465 | 155 | 161 | 0 |
| Lucca | 192 | 48 | 63 | 3 |

The second forest battle awarded 10 EXP and 3 TP, distinct from the first
battle's 15 EXP and 6 TP.

These values were independently decoded from the game-written save. The
forest sequence establishes bounded converted battles, Cyclone use, earned EXP/TP,
and an in-game save. Learned-tech advancement was observed later on the prepared
Cathedral fixture below.

## Separate Cathedral position fixture

Ordinary overworld navigation to the Cathedral was unresolved. To continue a
bounded checkpoint experiment, the runtime operator copied the game-written
save to `checkpoint-position-probe.sav`, changed slot `0x042A/0x042B` from
decimal `(31,37)` to `(25,35)` using the observed SNES after-event checkpoint
coordinates, and recomputed the checksum. The map remained `0x01F1`.

An independent complete-file comparison found exactly three changed raw bytes:
`0x0028` (checksum), `0x0452` (X), and `0x0453` (Y). This was explicit fixture
preparation, **not a production converter write or a general position mapping**.
Hashes and exact before/after bytes are in the machine-readable record.

Loaded through `content/ct-checkpoint.nds`, the fixture showed the party outside
the Cathedral: Crono HP `98/135`, MP `16/18`, and Lucca HP `77/101` in
`ct-checkpoint-260921-103536.png`. Upward movement and A reached building-entry
loading in `ct-checkpoint-260921-103559.png`. The subsequent battle is recorded
separately below.

Only this map/fixture coordinate correspondence has been observed. The branch
does not demonstrate an uninterrupted converter-only round trip, equivalent
story flags, or safe general cross-platform location transport.

## Cathedral battle and learned-tech advancement on the fixture

The Cathedral battle was won. Comparing the fixture input against
`checkpoint-after-battle-status.bin` independently confirms:

| Character | EXP | Remaining EXP | Total TP | Remaining TP |
|---|---|---|---|---|
| Crono | `465 → 497` | `155 → 123` | `161 → 165` | `0 → 0` |
| Lucca | `192 → 224` | `48 → 16` | `63 → 67` | `3 → 0` |

The 44-byte `checkpoint-after-battle-tech.bin` contains seven counts and 37
mask bytes. Lucca's learned count advanced `1 → 2` and single mask
`0x80 → 0xC0`, establishing a learned-tech transition on transferred character
and tech state within this prepared fixture.

`ct-checkpoint-260921-104130.png` records Frog after battle;
`ct-checkpoint-260921-104306.png` records acceptance of his correct name.
Recruitment then completed and a normal world save produced
`checkpoint-after-event.sav`. This evidence does not establish that the source's
recruitment/event flags were transported: the DS event was played independently.

## Completed event and normal DS save

`ct-checkpoint-260921-104326.png` records the world view after the event;
`ct-checkpoint-260921-104508.png` records the saved three-character party.
The game-written save has story counter `0x15`, roster
`00 02 04 01 80 80 80 80 80`, and reported joined mask `0xE8`.
Two Potions were used (`22 → 20`), healing Crono `59 → 109` HP and
Lucca `39 → 89` HP.

An independent full 512-byte event-buffer comparison found **exactly the same
two changes** as the original SNES event: relative `0x000` changed `0x12 → 0x15`
and `0x1EE` changed `0x51 → 0x0F`. Seven cross-platform differences remain
unchanged before and after the event, at relative offsets `0x004`, `0x01E`,
`0x052`, `0x055`, `0x056`, `0x144`, and `0x1D3`. The manifest records their
values. A matching event delta is useful bounded evidence, not authorization
to overwrite those other bytes or copy arbitrary story state.

## DS reload and resolved reverse-name failure

Normal reload of `checkpoint-after-event.sav` preserved Lucca HP `89/101`,
EXP `224`, and next-level distance `16` in `ct-checkpoint-260921-104729.png`.
`ct-checkpoint-260921-104819.png` showed Flamethrower, Hypnowave, and Fire Whirl,
confirming learned-tech state persisted through the game-written save and reload.

The first reverse attempt encountered the DS default Frog name `Ｆｒｏｇ`, whose
fullwidth characters the SNES name writer could not encode. The implemented fix
maps the limited supported width variants in the reverse planner and preserves
individual unsupported names with an explicit loss. The successful reverse report
records `Ｆｒｏｇ → Frog` as a derived assumption.

The reverse source was `checkpoint-after-event.sav`, slot 1; the template was
the independently played `story-snes-after.srm`, slot 2. The default SNES profile
produced `returned-after-event.srm` and `reverse-after-event.report.json`.
The exact command and hashes are in the manifest.

The returned save loaded in SNES. `ct-return-260921-104917.png` records Crono
EXP `497`, next-level distance `123`, attack `23`, defense `34`, and HP `109/135`.
The party showed Lucca HP `89/101`, Frog HP `128/128`, the correct ASCII Frog
name, and timer `1:41`. The later battle, normal save, and fresh-process reload
are recorded below.

This establishes a bounded return load after the manual DS position fixture.
Using the already advanced SNES template preserves its event state; it does
not demonstrate cross-platform transport of the recruitment flags.

## Returned SNES battle and level-up

The player opened the organ passage and won the stairs Gnasher battle on the
returned SNES state. `ct-return-260921-105357.png` records Lucca's level-up.
The 560-byte `returned-after-battle-status.bin`, captured read-only from
`0x7E2600`, independently confirms these changes against the returned save:

| Character | EXP | Remaining EXP | Level | Effective max HP | Max MP |
|---|---|---|---|---|---|
| Crono | `497 → 513` | `123 → 107` | `6 → 6` | `135 → 135` | `18 → 18` |
| Lucca | `224 → 240` | `16 → 160` | `4 → 5` | `101 → 114` | `18 → 20` |

Lucca's current HP remained `89`, current MP `17`, and attack `10`; defense
increased `26 → 27` and magic defense `12 → 13`. These observations demonstrate
a bounded returned-character battle and actual level-growth behavior.

A normal world-map save produced `returned-after-battle.srm`, recorded in
`ct-return-260921-105940.png`. Independent decoding confirms Crono EXP `513`,
next EXP `107`, total TP `167`; Lucca level `5`, EXP `240`, next EXP `160`,
HP `89/114`, MP `17/20`, and total TP `69`.

The owned emulator process was then terminated and freshly launched against the
same ROM and game-written SRAM. Normal Start/A/A input loaded slot 2 without a
savestate. `ct-return-260921-110049.png` confirms Lucca level `5`, HP `89/114`,
MP `17/20`, EXP `240`, next EXP `160`, attack `10`, defense `27`, and magic
defense `13`. Crono showed HP `90/135`, MP `14/18`; Frog showed HP `128/128`,
MP `17/17`. Launch details are in local `logs/returned-snes-reload.log`.

The trajectory still depends on the manually positioned DS fixture and the
independently advanced SNES checkpoint. It does not establish general story
transfer, general coordinate equivalence, or an uninterrupted converter-only
playthrough round trip.

## Recordkeeping and scope of this experiment

The machine-readable record retains report/save hashes and screenshots for the
completed stages. Converted inputs and later in-game saves remain distinct
artifacts so later writes do not erase the initial checkpoint.

The `*.default` profiles preserve template story, location, key items, and party
availability. Active-party writes only reorder the same unique members. Equal
story counters do not establish equivalent checkpoints. A successful source-side
recruitment is therefore not evidence that Frog or its associated event state
was transported to the converted DS save.

## Follow-up checkpoint experiment

The [September 25 checkpoint probe](cathedral-checkpoint-validation.md) tests
reverse recruitment transport into the original pre-event SNES template using
explicit experimental writes. It is separate from the trajectory above and does
not retroactively remove that trajectory's manual-fixture limitations.

# Magic access in the default profiles

[Research index](README.md) · [Stage 2d plan, magic](story-stage2d-plan.md#2-magic-at-spekkio) · [Findings data](../../data/magic_access_risk_findings.json)

Status: research finding, October 2, 2026. It is based on the code at commit
`252a681`, an offline scan of every recorded transport case and four new
harness sessions. No tracked source changed. The fix below was a proposal; it
was later implemented in `planners/techs.py` (a magic-access difference keeps the
template's tech unit), and the campaign profiles, now the defaults, carry magic
access with the event buffer. The code facts below describe commit `252a681`.

## Answers first

- **The risk is real, but no recorded conversion has hit it.** Every profile
  that owns `characters` copies the source's magic grant mask `0x1E0` and the
  tech counts, masks and TP that go with it. Nothing compares them with the
  template's story.
- **None of the 136 recorded transport cases changed `0x1E0`.** In each case the
  source and template already held the same byte. None of the 611 saves played
  in recorded reload cases has a counter and `0x1E0` that disagree.
- **Magic before Spekkio (confirmed in play).**
  - A post-Spekkio source onto a pre-Spekkio template shows Lightning, Ice and
    Fire in the Tech menu at counter `0x4C` (SNES) and `0x3C` (DS).
  - Spekkio's ceremony still runs. It sets `0x4D` and `0x0E1&02` and offers the
    fight, so nothing soft-locks.
  - Lightning was cast in that fight, after the ceremony. A battle before
    Spekkio was not reached.
- **Magic removed after Spekkio (confirmed on DS).**
  - A pre-Spekkio source onto a post-Spekkio template leaves counter `0x4D`
    with `0x1E0 = 00` and two techs each. The conversion reports no loss.
  - Talking to Spekkio again restored all of it, Crono included: `0x1E0 = 47`
    and counts 3/3/3. The [stage 2d plan](story-stage2d-plan.md) inferred that
    no later script grants Crono's bit. On DS that is wrong. SNES was not
    played.
- **Verdict.** This is a defect, but a mild one. A default profile writes
  story-coupled progression that the template's story does not support. Going
  forward it gives magic early, which is a sequence break. Going back it
  silently loses magic, which a revisit repairs (seen on DS only). Neither case
  soft-locked.
- **Smallest safe fix.** Treat a difference in `0x1E0 & 0x7F` as a reason to
  preserve the whole tech unit in `techs._preservation_reason`. The existing
  path then keeps the template's techs and reports each lost field. No
  recorded manifest output changes.

## Code facts

| What | Where |
|---|---|
| Write: `(source & 0x7F) \| (template & 0x80)` to `0x1E0` (SNES `0x07E3`, DS `0x0408`), together with counts, single masks, dual `E0`, triple `80`, total TP and next-tech TP | `src/saveconv/games/chrono_trigger/planners/techs.py:79-108` |
| Only guard: `_preservation_reason`. It covers unsafe loadouts, unconfirmed source techs, a missing or mismatched target IR, unconfirmed target techs and invalid techs | `techs.py:183-205` |
| `_valid_techs` checks ranges and the rule that counts match masks. It never compares `0x1E0` with the counts, the counter or `0x0E1` | `techs.py:208-227` |
| A changed `0x1E0` is reported as a loss only on the preservation path | `techs.py:111-162` |
| Callers: forward and reverse character planners | `planners/characters.py:122`, `planners/reverse_characters.py:137` |
| Run for every profile through `DEFAULT_PLANNERS` | `planners/profiled.py:23-31` |
| Profiles that own `characters`: `ds.default`, `ds.safe_v2`, `ds.source_inventory`, `snes.default`, `snes.source_inventory`, and every experimental profile | `src/saveconv/core/policies/capability_profiles.py:53-108, 122-309` |
| Profiles that do not: `ds.safe_v1`, `snes.safe_v1`, `snes.report_v1` | `capability_profiles.py:42-51, 82-88, 110-119` |
| CLI defaults: manual `snes-to-ds` uses `ds.safe_v1`, so it does not write `0x1E0`. `ds-to-snes` writes with `snes.default`, so it does | `directions/snes_to_ds.py:76`, `directions/ds_to_snes.py:108` |
| The only story comparison is W5, on a sidecar return in the crossing profiles. A first hop in those profiles is not checked | `planners/story_crossing.py:650-660` |
| Template compatibility is reported but does not block explicit-template conversions; only `auto-snes-to-ds` blocks incompatible templates. Whether its catalog would pick a template on the other side of Spekkio was not checked | `directions/snes_to_ds.py:507`, `cli_parser.py:403-409` |

No guard reads the template's story counter. The planners receive IRs, and
the IR has no event bytes. `story_crossing` reads events from raw slots, but
it runs only in the crossing profiles.

## Offline reach

`/tmp` scripts ran `transport_validation._convert` on all 22
`data/*_transport_cases.json` manifests (136 cases, no errors). Each script
compared counter `0x000`, `0x0E1` and `0x1E0` across the source, template and
output.

- `0x1E0` was written in all 136 cases, and techs were preserved in none.
- In every case the output's `0x1E0` equals the template's, because the source
  already matched. Templates at counter `0x51`, `0x57`, `0x5A` and `0x5D` (18
  cases, in `hp_accessory` and `story_crossing_2c`) hold `47` on both sides.
  All other templates are below `0x4D` and hold `00` on both sides.
- No case puts the source and template on opposite sides of `0x4D`.
- The 611 distinct saves in `data/*reload_cases.json` all satisfy the
  following: below `0x4D`, `0x1E0 & 0x7F = 0`; at `0x4D` or above,
  `0x1E0 & 0x41 = 0x41`.

So neither direction had been exercised, offline or in play, before this probe.

## Probe

The probe directory is `local-data/runtime-probe/magic-access-probe-20261002/`.
Conversions are under `conversions/`. They used ordinary `ct-convert` and the
default profiles: `ds-to-snes` with no profile flag (`snes.default`), and
`snes-to-ds --target-profile chrono_trigger.ds.default`. Every output's
checksum is valid. All input was ordinary, on ports 55398 (SNES) and 55399
(DS).

| Session | Conversion | Output at boot |
|---|---|---|
| `snes-P1b` | DS `d13` (`0x4D`, `47`) → SNES B7p2 slot 1 (`0x4C`, End of Time) | `0x4C`, `0x0E1 = 00`, `0x1E0 = 47`, counts 3/3/3 |
| `ds-P2` | SNES `s12` (`0x4D`, `47`) → DS `d12` (`0x3C`, Factory B1) | `0x3C`, `0x1E0 = 47`, counts 3/3/3 |
| `ds-P3` | SNES `s10` (`0x4C`, `00`) → DS `d13` (`0x4D`, End of Time) | `0x4D`, `0x0E1 = 02`, `0x1E0 = 00`, counts 2/1/2 |
| `snes-C1-template` | none: native B7p2 control | `0x4C`, `0x1E0 = 00`, counts 2/2/2 |

Boot identity passed in every session. The location region differed as usual,
and DS showed the known tertiary-location and character bytes. `snes-P1` is
kept: its boot step timed out (`ABANDONED.txt`).

**P1, SNES, magic before Spekkio.**

- **Tech menu at `0x4C`.** Crono shows `*Lightning` with Spincut greyed
  (`0002`), Marle `*Ice` (`0003`) and Lucca `*Fire` (`0004`). The native
  control shows only Cyclone and Slash (`snes-C1-template/.../0002`).
- **Status screen.** The "Lightning" element badge appears in both P1 and the
  control (`0001` in each), so the badge does not read `0x1E0`.
- **Spekkio.** After three laps and a talk, he says "Very good!" (`0013`), then
  "Ipso facto, meeny moe… MAGICO!" (`0014`), then "So! Fortified with magic!
  Wanna try it out?" (`0016`). He named no elements, which fits the per-character
  grant being skipped because the bits were already set.
- **Battle.** A retry after a harness timeout pressed A twice, which accepted
  the fight. Lightning was cast on Spekkio (`0025`–`0027`).
- **After the fight** (`captures/after-spekkio`): `0x4D`, `0x0E1 = 02`,
  `0x1E0 = 47`, counts unchanged. The story advanced normally.

**P2, DS, magic in the Factory at `0x3C`.** Crono shows `*Lightning` (`0001`)
and Marle `*Ice` (`0003`). No battle was reached cheaply: the doors near the
B1 save point did not open. Casting before Spekkio was therefore not observed.

**P3, DS, magic removed.**

- **Before the talk.** Crono's single techs are Cyclone and Wind Slash, with no
  Lightning (`0008`), at `0x4D`.
- **Talk without laps.** Spekkio says "The gal with the ponytail has the power
  of water" (`0014`) and "That girl with the goofy glasses… Her power is fire"
  (`0015`), then "MAGIC-O!" (`0016`). Then "Marle learned to use magic!"
  (`0021`) and "ca learned to use magic!" (`0023`), with "ca" being Lucca's
  name in this save. Then "So! All fortified…" and the fight prompt (`0025`).
  The fight was declined.
- **After** (`captures/after-grant`): `0x1E0 = 47` and counts 3/3/3. Crono's
  bit came back with no line of his own, and Crono now has `*Lightning`
  (`0029`).

Screenshot numbers refer to `<session>/screenshots/NNNN-*.png`.

## Recommendation

**Fix.** In `techs._preservation_reason`, after the validity check, add:

```python
elif source_techs["magic_access_mask"] & 0x7F != target_techs["magic_access_mask"] & 0x7F:
    reason = "Magic access 0x1E0 differs from the template; tech state follows the template's story"
```

`emit_tech_state` then preserves the whole unit and reports each changed field
as a loss:

- counts and masks;
- `0x1E0`;
- TP.

**Why this rule.**

- It covers both directions.
- It needs only IR fields the planner already has.
- It keeps the unit consistent. Writing only part of it would allow a count of
  3 without the bit, or the bit without the count.

**Cost.** Two post-Spekkio saves that differ only in a later-visit bit (Frog
`0x10`, Robo `0x08`) would also keep the template's techs. That is
conservative.

**Narrower alternative.** Compare the two saves' counters across `0x4D`. That
needs event access the tech planner does not have, so it is a larger change.

**Effects.**

- No recorded transport manifest output changes: all 136 cases have equal low
  bits.
- In P1–P3 the techs would be preserved, with losses reported.
- The crossing and history profiles would reject such conversions through the
  existing preservation check (`player_state_guard`). This matches W5.
- Tests: one focused planner test per direction, checking preservation and the
  `0x1E0` loss.

**Assumption most likely to be wrong.** Two assumptions here are uncertain:

- that early magic is harmless beyond the sequence break;
- that the SNES revisit restores Crono as DS did.

Neither the R-Series fight with early magic nor an SNES revisit was played.

## Limits

- **Harness timeouts.** Many `GET_STATUS` or `SET_PAUSE` requests timed out.
  The retrying helper re-sent failed tokens, so the action logs are not
  frame-exact replays. One retry accepted Spekkio's fight in P1.
- **Battle before Spekkio** was not observed.
- **Revisit on SNES** was not played.
- **Spekkio with Crono inactive** was not tested.
- **No in-game saves were made**, so nothing was frozen.

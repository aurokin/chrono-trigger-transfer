# Character families: ROM parity and T1 state check (M9)

October 17, 2026. Milestone M9 in [project-completion.md](../../plans/project-completion.md);
tier T1 in [process.md](../../plans/process.md). Data: [character rules](../../data/character_rules.json),
[behavior matrix](../../data/character_behavior_matrix.json).

## The argument

The game's behaviour for a character depends only on the saved character state and the
rules the ROM applies to it. If both ROMs apply the same rules, and the converted save holds
the same state, the converted character behaves exactly as the native one would. So the
eleven behaviour families close on two checks instead of per-scene gameplay:

1. **ROM parity.** The SNES and DS code and tables that act on character state were read and
   compared. They are identical, except for the differences listed below.
2. **State check (T1).** Every corpus save is converted to the other platform. The output
   must hold the source's true state, and every field the game recomputes must obey the
   target platform's formula.

Gameplay (T3) was needed only where the platforms' rules differ.

## ROM parity

Static reading of both US ROMs, with each rule checked against every checksum-valid native
save in local data (1672 SNES records, 1314 DS blocks). Addresses and counts are in the
rules file.

| Rules | Verdict |
|---|---|
| EXP table, HP/MP growth brackets, caps, level-up step | Identical |
| Stat growth (`base = min(99, baseline + growth × (level−1) / 100)`; speed never grows) | Identical |
| Techs: TP per tech, learning order, magic gate (event `0x1E0`), dual/triple requirements, rock triples (recomputed on menu exit), MP costs | Identical |
| Menu-derived stats: current stats, attack, defense, max HP, earrings, Third Eye | Same formula; caps differ only past ordinary values ([equipment stats](campaign-differential-validation.md#ds-only-items-m8)) |
| Equipment records (stats, effects, elements, status) of all 188 shared items | Identical, except one primary-record byte on Ayla's fists |
| Stat tabs: effect | Identical (base and baseline +1) |
| Stat tabs: when usable | **Differs**: SNES checks the base stat against its cap, DS the gear-raised current stat |

The stat-tab gate is a native platform difference. A converted save behaves as a native
save of the target platform would; there is nothing for the converter to carry.

## Character record map

True state is carried; recomputed bytes are derived for the target or left to the game.

- **Carried:** level, total and next-level EXP, base and current HP/MP, base stats, growth
  baselines, total and next-tech TP, equipment, learned-tech counts and masks, magic access,
  and the tech flags byte (SNES `+0x02`, DS `+0x06`).
- **Tech flags.** Bit `0x10` means all eight single techs are learned, and the SNES stops
  awarding TP while it is set. It was template-owned until this check. A SNES template whose
  character had all eight techs would have kept the bit over a source with fewer, and that
  character could never learn again on SNES. The byte now travels with the tech unit.
- **Recomputed by the game:** current stats, attack, defense, effective max HP (SNES
  `+0x36..+0x40`, DS `+0x08`, `+0x44..+0x4C`), DS elemental defense `+0x4D..+0x50`, rock triple
  bits, Ayla's fist weapon.
- **Template-owned, harmless:** SNES `+0x41..+0x4E` (battle cache rebuilt at every battle),
  SNES `+0x31` (speed-tab counter nothing reads), DS padding `+0x07`, `+0x1A..+0x1B`,
  `+0x5E..+0x5F` and zeroed reserves, per-character constants (SNES `+0x01`, DS `+0x04`,
  `+0x05`).

## State check (T1)

[`test_character_invariants.py`](../../tests/games/chrono_trigger/test_character_invariants.py)
converts all 187 corpus saves (47 native pairs, both sides, 74 unpaired SNES saves and 19
public DS slots from `08` to `D6`, with Ayla and Magus joined) onto the earliest native
template of the other platform. The campaign profile is used, or
the default profile for the few saves the campaign does not admit. For every joined
character:

- the output's true state (the carried list above, gear compared as DS IDs) equals the
  source's, and so does the tech unit whenever it transfers;
- derived stats equal the target platform's formula, HP and MP stay within their maxima;
- EXP to the next level is within the table value (or the join record's value before the
  first level-up), learned-tech masks are the top `count` bits, TP to the next tech is within
  the table value, or 0 while magic-gated, and the all-singles flag implies eight techs.

DS-only gear is expected as empty on SNES (the DS-only item policy). Each rule is first
checked on the native source. All 184 pass. Two public saves hold a tech mask that is not
the top `count` bits (Ayla with eight techs and an empty mask; Frog with two techs and a
full mask); they are excluded from the rule check as invalid source data, and their state
must still carry.

## Family verdicts

| Family | Verdict | Basis |
|---|---|---|
| growth-and-thresholds | Closed (T1) | Identical EXP/growth tables; state carried; EXP rule holds |
| permanent-stat-boosts | Closed (T1) | Tabs live in base and baseline, both carried; usability gate is the native difference above |
| hp-accessories | Closed (T1) | Identical earring rule; derived max HP and HP clamp checked |
| equipment-bag-accounting | Closed (T1) | Same item records; equipment and bag carried (round trips in the campaign differential) |
| single-tech-learning | Closed (T1) | Identical TP tables and gate; tech unit and TP rule checked |
| dual-tech-learning-and-use | Closed (T1) | Identical requirements, derived from carried singles and party |
| magic-access-boundary | Closed (T1) | Identical gate; magic access travels with the tech unit |
| rock-triple-tech | Closed (T1) | Identical rock tables; bits recomputed from carried gear on menu exit |
| other-equipment-effects | Closed (T1) | All shared item records identical |
| later-party-and-caps | Closed (T1) | Same tables for all seven characters; corpus reaches `D6` with all seven joined, on both platforms |
| opaque-character-state | Closed (T1) | Every record byte classified above |

## Fair and household history (CT-021)

Silver Points (`52`), the cat count (`53`), the trial and cat interactions (`54`..`56`, the
telepod bits in `56`), the prize and house flags (`5D`, `5E`) and Cat Food (`5F`) are all event
bytes. The campaign profile carries the whole event buffer, so this history travels
unchanged. Earlier static audits found the consumers identical on both ROMs: the seven juror
predicates, the 206-byte household initialisation block and the prize branches
([fair history](fair-history-validation.md)). Random draws at the fair are each platform's
native behaviour. The per-family profiles (cat/candy, Silver Points, household) remain for
the default story-preserving path.

## Not verified

- The DS instruction that applies a stat tab was not found; that it also raises the baseline
  is inferred from saves.
- Special weapon and accessory battle effects were compared as data, not handler code.
- Gold Earring and Third Eye appear in no save; their rules come from the code alone.
- Join-time scaling of a new character to party level was not compared.

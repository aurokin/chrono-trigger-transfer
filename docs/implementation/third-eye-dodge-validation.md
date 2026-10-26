# Third Eye dodge sampling

October 25, 2026. [Question](../../plans/playthroughs.md#te--third-eye-battle-dodge-sampling-october-25-2026) · [Data and reproduction evidence](../../data/third_eye_dodge.json).

No Third Eye converter defect was demonstrated. Each group received **100 eligible
physical attacks** from three Hetakes (enemy `5E`, level 1, hit 8) in USA Guardia
Forest `13`. Solo Crono was level 67, base/battle evade 33, menu evade 66,
Third Eye equipped, defense 107, maximum HP 999; these battle covariates matched
on both platforms. No items were created or game memory written.

| Group | Dodges | 95% Wilson interval |
|---|---:|---:|
| DS native | 93/100 | 86.3–96.6% |
| DS converted round trip | 93/100 | 86.3–96.6% |
| SNES game-written control¹ | 93/100 | 86.3–96.6% |
| DS → SNES converted | 94/100 | 87.5–97.2% |

The DS native and round-trip runs matched all 100 attackers, outcomes and damage values;
they are a paired deterministic control, **not 200 independent trials**. The
SNES converted/control difference was +1.0 percentage points; SNES converted versus
native DS was +1.0 points. Interval overlap does not prove statistical equivalence.

Both ROMs rebuild battle evade from base stats and apply Third Eye as
`min(255, floor(evade × 5 / 2))`: here 82. Hit threshold is `floor(8 × 100 / 82) = 9`,
accepted when the roll is ≤9. Both use the same 256-byte permutation modulo 100:
30 entries hit, giving an **88.28125% dodge reference** for a uniform table index.
The reference lies within all four intervals. The JSON records ROM addresses
and hashes. Actual encounter decisions also consume this deterministic stream;
Wilson intervals are descriptive and do not account for serial dependence.

**Menu cap checks pass both directions.** Native SNES Ayla base 52 / stored 104
converted to DS 99; removing/re-equipping Third Eye reproduced 99. Native DS Ayla
base 90 / stored 99 converted to SNES 180, unchanged by menu recalculation. Loaded
and game-recomputed derived fields matched. These high-cap cases were menu checks;
their battle dodge rates were not sampled.

Measurement used neutral 16-frame harness steps and fresh result-type 3 (damage)
or 5 (miss) transitions for hit/evade properties. Stale descriptors, other targets,
drains and tool-validation pilots were excluded. Result visibility and HP-loss
counter audits are retained. Every primary battle was then won, saved normally,
and freshly reloaded. SNES endpoint comparisons are exact; DS comparisons retain
only the eight known load-zeroed character scratch bytes. DS save counts remain at their native cap
of 99; +9 EXP, +48G and fresh loads corroborate both new saves.

¹ The SNES control is an existing **SNES game-written ending/New Game+ descendant
of an earlier DS → SNES conversion**, not an independent full SNES-origin run.
Accessories were equipped in normal menus and frozen before sampling. The
independent native SNES level-38 Magic Cave pilot is supplementary only: different
stats/encounter, small counts and unfinished endpoints. Other enemies, levels,
statuses, regions, high-cap battle rates and an unequipped baseline remain untested.

All owned sessions are stopped; private payloads and failed attempts remain under
`local-data/runtime-probe/pending-20261025/third-eye/`. No conversion code changed.
T0: Ruff, basedpyright, Xenon; **4,191 + 2,885 tests passed**, each at **100% coverage**
with private data and `/nonexistent` respectively (5 / 1,311 skips).

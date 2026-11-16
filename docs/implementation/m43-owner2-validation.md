# M43 owner DS → SNES gameplay continuation

**Primary relay complete:** the owner's converted DS lineage played continuously
from Cathedral counter `15` through Yakra, Leene's rescue, Marle's recovery, the
return to 1000 A.D., all seven trial votes and the prison cell (`2D`). No
reconversion advanced the lineage. Conversion commit `8e33727`; relay harness
`18ab97c`. [Machine-readable evidence](../../data/m43_owner2_play.json).
Private saves, screenshots, actions, comparisons and reports remain under
`local-data/runtime-probe/audit-20261115/play-owner2/` in the main checkout.

| Inherited menu audit | Result |
|---|---|
| Active party; levels, HP/MP, visible stats, EXP; four equipment slots | Matched original DS values on both templates; individual rows in JSON |
| Bag and keys | Matched contents: Tonic, Heal, Pendant, PowerGlove ×1; early-template bag order differs |
| Learned singles | Cyclone and Slurp matched; shown costs 2/1 MP; source costs not independently audited |
| Gold and time | 1035G matched; 00:58 display consistent with 3476 source seconds plus menu time; sub-minute precision unverified |
| Options | SNES battle/message speed 1 versus DS 5 observed; full options ownership/mapping remains unverified |

Primary inherited play included the inn, Iron Blade purchase/equip, an accidental
67-Tonic purchase, battles, organ and east switch. The relay won the central HQ
fight, used Fire Whirl (Crono MP `10→8`, Lucca `16→15`), played the organ
(`FF:12→16`), won the north-hall fight and defeated Yakra on the first attempt.
Late/misdirected operator healing caused one Lucca KO. Field Tonics restored
her after battle. The real Chancellor was freed. The first `1C` exit missed
Frog's farewell, as the earlier native-route record did; re-entry through the
main stairs triggered it (`A1:03→23`) before Marle's recovery. Forest Blue Eaglets
and two canyon encounters were won; the Gate Key and 1000 A.D. return followed.
No prison parcel or escape was attempted. Input/menu retries and refused freezes
are retained; only actual game-written saves qualify below.

| Story-change checkpoint | Fresh SNES reload | Original-sidecar DS return |
|---|---|---|
| Rescue `1C` | All ten regions exact | Exit 0, no losses; 119-byte delta from prior return |
| Marle `21` | All ten regions exact | Exit 0, no losses; 14-byte delta |
| Prison `2D` | Nine exact; tertiary tuple `(20,31,1)→(17,32,2)` refreshed | Exit 0, no losses; 69-byte delta |

The prison tuple refresh matches the recorded native field reload. SHA-256s,
exact byte deltas, original sidecar paths and all inherited checkpoints are in
JSON. The final DS return also booted at the correct cell save point. Its raw
comparison exits 2: eight documented character bytes zero, tertiary location and
scene locals refresh. A native DS `2D` boot control confirms those categories;
nine of ten changed local values match its runtime, and the tenth is the saved
facing (`2` versus native `0`). These are classified rewrites, not an exact boot
comparison. Both DS sessions used melonDS DS with JIT disabled.

Trial captures show pendant-first pickup, attempted sale and candy dragging,
matching inherited `54=08`, `55=B3`. Answers were “I did”, “No”, “Not at all”;
final `50=00`. Votes in order were **G/G/G/G/N/N/N**, stored tally `51=04`.
The documented predicates explain the three inherited-history guilty votes and
the random cat juror's guilty branch; the last three are innocent. The verdict
and prison-office dialogue acknowledged guilt. Every vote has a screenshot in JSON.

Native same-counter event/player differences are individually classified.
Player differences reflect source levels/names/order, battles, KO, healing,
shopping, elapsed time, saves and route. Events retain the owner's Canyon chests,
Silver Points, fair/inn history; `1C` additionally predates the farewell and `2D`
has four guilty votes versus the native reference's one. **Finding:** inherited
`A9&20` remains semantically undecoded; it is present in the original DS source
and unchanged here. No converter defect was established; no T1 pass is claimed.

Not verified: optional secondary continuation beyond its inherited HQ checkpoint,
unavailable roster/reserve and full tech lists, independent source MP costs,
full options mapping, identical-input native replay, earlier DS-return boots,
or the meaning of `A9&20`. All six relay sessions are stopped and ports free.
T0 passed (exit 0; private 4627 passed/5 skipped; public 3318 passed/1314 skipped;
both 100% coverage). Leak scan passed. No conversion code or tests changed.

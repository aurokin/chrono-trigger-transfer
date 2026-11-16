# M43 LONG-SNES: continuous play through `88`

November 15, 2026. **Incomplete: reached `88`; ending and New Game+ remain open.**
[Question](../../plans/playthroughs.md#m43-real-saves-and-continuous-play-november-15-2026) ·
[Evidence](../../data/m43_play_long_snes_validation.json) ·
[Playthrough index](../../data/playthrough_results.json).

At `8e33727aaea6939a7a8f6455a621fe34f6e33090`, the default campaign CLI converted
native DS `mel6C` slot1 onto earliest SNES `fair_pre` slot1, default policy and
sidecar auto. The SNES lineage was exported **once**. Every later session reloads
its own played save; returned DS files never advance the lineage. Reports, saves,
controller logs, captures and sessions remain under ignored
`local-data/runtime-probe/audit-20261115/play-long-snes/`.

## Played and checked

The first runner reached `6F`. Relay2 continued Ioka's festival and soup contest,
Dreamstone acquisition, Gate Key theft, Ayla recruitment (`78`), Kino's forest
scene (`7B`), one forest battle and six cave encounters, Nizbel, Gate Key
recovery, Chief's Hut farewell (`7D`), three escaped mountain encounters and the
Mystic Mountain jump to End of Time (`7E`). Ayla left and Crono/Marle/Lucca returned.
The End of Time healing sparkle restored the party before saving. No RAM/save
edits, emulator states, repeated scenes, wrong joins, KOs or Revives in relay2.

| Counter | Save | SHA-256 | Fresh reload | Return to original DS |
|---|---:|---|---|---|
| `6F` (prior runner) | 35 | `33520e1976dc3d478533992d7cde10174c5b3cf0db7f70695b9002fc22896f9a` | Ten regions exact | Exit0, losses[] |
| `78` | 36 | `57fe6001b391e85668cec43b80d731d47556cd8bbe6b124b22089fc4633eaf27` | Ten regions exact | Exit0, losses[] |
| `7B` | 37 | `84e5ec090c3faa5e108af86b90b11f42515937fbfdb05bb4e4374c766b4ea2c2` | Ten regions exact | Exit0, losses[] |
| `7E` | 38 | `6204af09409c637dc1274214614227d3f2fa9c30207555f48d36c865aeb23657` | Nine exact; native-qualified location update | Exit0, losses[] |

| `88` | 39 | `6b0bc06fea3a27cc5c053466544c33ca3cbfab18c979aae3d4f84aa34c721721` | Ten regions exact | Exit0, losses[] |

Every return explicitly used the original export sidecar and original DS `mel6C`
template. Names and unselected slots remain exact. The earlier `7B→7E` returned event
changes are `000:7B→7E`, `158:00→01` and the field-save latch `1CF:00→80`.

Relay3 resumed the frozen `7E` lineage: Melchior repaired the Masamune (`81`),
Frog joined after the Cyrus flashback (`84`), Magic Cave opened (`87`), one cave
fight and Frog’s magic dialogue passed, then the castle approach reached `88`.
Two canyon fights and one woods fight won; one woods encounter escaped. No KOs
or item consumption. A dialogue batch entered the party selector; cancellation
retained Crono/Frog/Marle. Frog had not visited Spekkio for Water at the relay3 stop.


## Classified differences and limitations

- `78/7B`: eight event residuals and battle scratch `1EE` are unchanged since `6F`.
  Roster/joined match. The `7B` secondary entrance mode differs by ordinary exit
  movement; primary world location is exact.
- `7E`: all 50 residual events against the independent public SNES reference are
  unchanged from the initial export, except the native-verified Ayla recruitment
  low bits at `160`. Barter drops, Jerky absent since the source, names, gear,
  levels and healing reflect independent play. Secondary mountain exit x7 versus
  x5 is the same path residue classified by [M18](m18-late-play-validation.md).
- Raw `7E` reload **remains false**: tertiary x/y `12,12→24,22`. These are exactly
  the two differences in the retained M18 native SNES `7E` control; all nine other
  regions are exact. The qualified result passes, without changing the raw report.
- Against first-cycle native DS `7E`, returned events differ only at documented
  route residue `1D1` (semantics unconfirmed; source preserved) and template-owned
  scratch `1EE` (unchanged from original DS). No unexplained residual or demonstrated
  converter defect. The old report's admission-table diagnostic remains a limitation,
  not a CLI refusal; each campaign return exits0 with no losses.
- Ordinary play used one Mid Tonic before the festival, Chief's Hut rest, one Mid
  Ether and one Mid Tonic before Nizbel, two Ethers and three Mid Tonics in the boss.
  The controller helper's lightning cadence/MP reserve were adjusted during combat;
  a post-victory heal check reported `tech-not-executed` after boss HP reached zero.

At `88`, all public event residuals are unchanged from the initial export except
played cave progression `0F3` (matches native DS88) and battle scratch. Against
retained first-cycle native DS88, returned events differ only at template-owned
`14C/1EE` and previously known route residue `1D1`. Slots2/3 remain exact in both
platforms. Public consumables, gear, names and Jerky reflect independent history;
castle entrance tuples reflect the walked path. No demonstrated converter defect.

Relay4 learned Frog's Water (`1E0:47→57`; single count2→3), healed at EOT,
restocked in Truce and completed both castle-wing visits, Ozzie's introduction,
three castle formations and both Slash forms (3200/5200 HP), then collected
Slasher. Multiple Crono/Frog KOs, five Revives and two Tonics in the second form
are player variance; no wipe or reload retry. One Ether was consumed; helper item
labels do not prove a consumption count. One Shelter restored the party afterward.

Save43 (`s12/frozen/checkpoint-88-slasher.srm`) SHA-256
`e5dfcf8854ad60fe1f086bdb538bd38f166ffdb0e9f0c72bd86cff86f18e2cc2`
fresh-reloads with all ten regions exact. Every relay4 return exits0/losses[] with
the original sidecar. Save40's raw reload remains false for tertiary31,16→24,22:
the native EOT reset behavior, with different starting coordinates; other regions
exact. Save41/42/43 are all exact. Final progression matches retained native DS
`s23/frozen/m15-88-slasher.sav`; residual004 is inherited source history,
14C/1EE template-owned and1D1 known route residue. Public residuals are unchanged
from88 apart from native-matched progression and battle scratch. No demonstrated
converter defect. Controller helper initialization, target and pending-heal issues
are retained in the logs; ineffective magic was corrected to physical attacks.

**Relay4 did not reach any next requested counter; the three-checkpoint aim was
not met.** Stop is still88, after Slash. Flea, later counters, Lavos, ending/credits,
New Game+, identical-input native replay and returned-DS play remain unverified.
Resume from save43 using scratch `stop-note.md`. All owned sessions are stopped.
T0 results are recorded in the JSON evidence. This does not close LONG-SNES/M43.

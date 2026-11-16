# M43 LONG-SNES: continuous play through `89`

November 15–16, 2026. **Incomplete: reached `89`; Magus onward remains open.**
[Question](../../plans/playthroughs.md#m43-real-saves-and-continuous-play-november-15-2026) ·
[Evidence](../../data/m43_play_long_snes_validation.json) ·
[Playthrough index](../../data/playthrough_results.json).

At `8e33727aaea6939a7a8f6455a621fe34f6e33090`, the default campaign CLI converted
native DS `mel6C` slot1 onto earliest SNES `fair_pre` slot1, default policy and
sidecar auto. This lineage was exported once. Every later session reloads its
played save; returned DS files never advance it. Raw evidence remains under ignored
`local-data/runtime-probe/audit-20261115/play-long-snes/`.

## Played and checked

Earlier runners reached6F, festival/Dreamstone/theft/Ayla78, Kino7B, Nizbel and
GateKey recovery, farewell7D, mountain gate/EOT7E, repaired Masamune81, recruited
Frog84, opened Magic Cave87 and reached the castle88. Relay4 learned Frog's Water,
restocked, defeated both Slash forms and collected Slasher. Relay4's KOs and item
use are recorded player variance; no wipe/reload retry.

Relay5 equipped Slasher and Frog's Iron Suit, retained the Masamune, defeated Flea,
cleared both return corridors and all three right-wing illusions, then played the
inner hall, conveyors, stairs, one trap fall and prison. Collected prison supplies,
returned by the eastern warp and crossed the eastern trap route. Cleared upper
stairs, horde and statue halls, then all four Ozzie switches and the fall scene89.
One extra statue fight followed an A batch; ordinary operator variance. No KOs,
Revives, wipes or reload retries. Two Shelters and one Mid Ether were consumed;
final inventory and controller limitations are recorded in the JSON evidence.

| Counter/save | SHA-256 | Fresh reload | Return to original DS |
|---|---|---|---|
|6F/35|`33520e1976dc3d478533992d7cde10174c5b3cf0db7f70695b9002fc22896f9a`|Ten exact|Exit0/losses[]|
|78/36|`57fe6001b391e85668cec43b80d731d47556cd8bbe6b124b22089fc4633eaf27`|Ten exact|Exit0/losses[]|
|7B/37|`84e5ec090c3faa5e108af86b90b11f42515937fbfdb05bb4e4374c766b4ea2c2`|Ten exact|Exit0/losses[]|
|7E/38|`6204af09409c637dc1274214614227d3f2fa9c30207555f48d36c865aeb23657`|Nine exact; native EOT reset|Exit0/losses[]|
|88/39|`6b0bc06fea3a27cc5c053466544c33ca3cbfab18c979aae3d4f84aa34c721721`|Ten exact|Exit0/losses[]|
|88/43, Slasher|`e5dfcf8854ad60fe1f086bdb538bd38f166ffdb0e9f0c72bd86cff86f18e2cc2`|Ten exact|Exit0/losses[]|
|88/44, Flea|`c38acaf70093df9e468063b3f4b30fc74fab7c14e2e45b4798952c29c494ece8`|Ten exact|Exit0/losses[]|
|89/45, Ozzie|`a1d4675f289a62d5c677905a6bb74c746f108982b03e40faf494418d08f8c7f5`|Nine exact; field-load copy|Exit0/losses[]|

Every return explicitly uses the original DS6C template and original export
sidecar. Unselected SNES/DS slots2/3 remain exact through89. At45 the raw reload
**remains false**: only tertiary AE(53,61,0) becomes primary AE(56,52,1).
This is the documented native [field-load primary-to-tertiary copy](campaign-differential-validation.md),
not an altered raw report. Earlier EOT reload exceptions remain recorded in JSON.

## Differences and limitations

Inherited public-reference residuals remain unchanged categories. Flea progression
A3/D5 matches native DS25. Against native DS27 after Ozzie, residual004 is source
history;00A/00B are optional castle chests;01E/01F prison pickups;AD/AE/D0 trap route;
14C/1EE template-owned;1D1 known route residue. The retained M18 native89 and chest/
trap classifications support these categories. No demonstrated converter defect.

**Relay5 passed no next required story checkpoint; the9F/AB aim was not met.**
Magus,9F/AB/BD/CF/D3/D5/D6, Lavos, ending/credits, New Game+, returned-DS play and
identical-input native replay remain unverified. Save45 resumes at the Ozzie save
point, fully rested Crono21/Frog20/Marle21. No Mid Tonics; inspect healing stock and
gear before Magus. Scratch `stop-note.md` has exact resume commands. All owned
sessions are stopped. T0 results are in JSON; LONG-SNES/M43 remains open.

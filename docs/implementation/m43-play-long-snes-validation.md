# M43 LONG-SNES: first continuous checkpoint

November 15, 2026. **Incomplete: reached `6F`; the ending and New Game+ remain open.**
[Question](../../plans/playthroughs.md#m43-real-saves-and-continuous-play-november-15-2026),
[results](../../data/m43_play_long_snes_validation.json),
[playthrough index](../../data/playthrough_results.json).

At `8e33727aaea6939a7a8f6455a621fe34f6e33090`, released-default CLI behavior converted
native DS `mel6C`, slot 1, onto earliest SNES `fair_pre`, slot 1. Campaign profile,
default policy, sidecar auto; no converter changes. The original export and sidecar,
reports, controller logs, captures and every session remain under ignored
`local-data/runtime-probe/audit-20261115/play-long-snes/`.

One SNES lineage played Medina's wardrobe gate, the End of Time prehistoric pillar,
Mystic Mountain's two Reptite battles and Ayla introduction, then the descent to
world `1F3 (49,89)`. The first descent Runner encounter was defeated; three later
optional encounters were escaped. Aura, elemental magic and combined techniques
worked; one Ether was consumed. KO characters returned with 1 HP after battle.
Dialogue pulses temporarily entered `AAAAA` on Ayla's naming screen; controller
input restored `Ayla` before confirmation. No RAM/save edits or emulator states.

## Checkpoint evidence

- Initial boot and fresh-process `6F` reload: **all ten SNES regions exact**.
- Ordinary slot-1 save count **35**, frozen SHA-256
  `33520e1976dc3d478533992d7cde10174c5b3cf0db7f70695b9002fc22896f9a`.
- Return onto original DS source with original export sidecar: **exit 0, no losses**,
  sidecar applied, names exact. Against the original DS source (the first return's
  baseline), 97 slot bytes change. The only event change is `000:6C→6F`; player,
  inventory, location, timer/checksum and derived DS progression changes are recorded
  in JSON. Marle learned Cure, and Lucca reached level 15.
- Against native SNES `snes_save37_prehistory`: all three locations, roster and joined
  mask exact. Events differ at `004/011/013/051/054/055/058/0A4`, unchanged from the
  independent inputs, plus known battle scratch `1EE` (`00` versus `0F`). Character,
  gear, names, bag and gold differences are inherited or battle/healing variance;
  barter drops are Petal 2 versus 4 and Horn 1 versus 2. Campaign keys match.
- No unexplained residual or demonstrated converter defect in this stretch.
  The return report's old `story.delta` diagnostic says `6F` was never observed
  natively and labels that diagnostic rejected, although the campaign conversion
  succeeds. Retained as a diagnostic limitation, not a refusal or gameplay defect.

## Resume and limits

Owned sessions `s01` and fresh reload `s02` are stopped; UDP **56020** is free.
Resume from `s01/frozen/checkpoint-6f.srm`, keeping the original sidecar and DS source;
exact commands and route lessons are in scratch `stop-note.md`. Heal before further
battles: active HP is **116/80/1**, MP **8/5/29**. Next: Ioka festival to `78`, Kino to
`7B`, then every remaining brief checkpoint. No identical-input native replay,
return-DS gameplay, later campaign, Lavos victory, ending/credits or New Game+ was
verified. This record does not close LONG-SNES or M43.

# Early-party converted behavior block

**Completed historical protocol.** The
[result report](../../docs/implementation/early-party-runtime-validation.md) records
actual acceptance and deviations from this protocol. Use the
[current roadmap](../../docs/overview/roadmap.md) for new work.

Completed September 29, 2026, with recorded evidence qualifications. This is a bounded CT-023 acceptance block for the
inspected US games, using ordinary native saves and the existing
`source_inventory` profiles. It does not advance story ownership.

## Scope and starting points

| Destination | Native source | Starting Crono / Marle TP | Equipment |
|---|---|---|---|
| DS | SNES equipped pre-Cyclone | 4 / 3 | Sword 02 equipped; one spare 01 |
| DS | SNES equipped pre-Aura | 10 / 9 | Sword 02 equipped; one spare 01 |
| SNES | DS pre-Cyclone | 4 / 4 | Sword 01 equipped; no spare |
| SNES | DS pre-Aura | 9 / 9 | Sword 01 equipped; no spare |

The source files and previously checked conversions are recorded in
[the learning conversion cases](../../data/early_party_learning_transport_cases.json).
The execution froze its manifests, CLI plans, reports and outputs under
ignored `local-data/runtime-probe/early-party-20260929/`.

## Direct routes

For each of the four starts:

1. Load the converted file, save normally, and reload in a fresh process before
   testing behavior. Compare the complete mapped regions with the saved file.
2. Win one ordinary Gato battle. Record the learning message, participant state,
   exact TP/countdown changes, learned counts and masks. After capturing battle
   settlement, heal normally to match the existing healed native learning
   controls, recording incidental lunch flags. Save and freshly reload.
3. Use the newly learned technique in battle. Cyclone must have its own action
   and MP evidence. Aura and Aura Whirl must each have separate action, MP and
   actual healing captures; their combined deduction alone proves neither.
4. Settle the battle and save before healing. Freshly reload and compare the
   actual spent MP and post-battle HP, accounting for intervening enemy damage.

The Aura routes additionally exercise Crono's weapon exchange `02 → 01 → 02`,
with bag-plus-equipped quantities conserved. The SNES direct route first buys
and equips the upgrade normally; record its gold cost and merchant interaction
separately. Freeze both the unhealed use checkpoint and the later gear endpoint.

## Native controls and actual returns

Add a standalone native Aura-use control and native weapon swap-back/re-equip
control on each platform. Existing native learning and Cyclone/Aura Whirl use
records remain immutable. Gear controls start from naturally acquired equipment
or an ordinary shop purchase, and include normal saves and fresh reloads.

Convert each direct route's actual game-written endpoint back into its original
native source template. The Cyclone reverse source is the unhealed use save;
the Aura reverse source is the explicitly recorded later gear save. Each of the
four return legs must pass immediate normal-save/fresh-reload acceptance, actual
use of the imported learned technique, and a subsequent unhealed save/reload.
The Aura return legs also check the imported bag/equipment exchange.

## Required evidence and limits

- Record complete events, characters, techniques, ordinary/key inventory,
  names, party, resources, location history and the applicable scene locals.
- File conversion must be loss-free, preserve all target event bytes and all
  other unowned bytes, and leave every input file unchanged.
- Reload expectations are fixed independently of each candidate capture. The
  eight established DS character-byte differences stay explicit; any different
  observation requires investigation rather than a broader mask.
- Capture menu selection, queued action, participant identities, MP deductions
  and visible effects separately. Exact random damage or healing equivalence
  is not claimed from unmatched stats or random states.
- Each platform has one runtime owner and an isolated process, config, save
  directory and command port. Use the qualified runtime with ordinary inputs,
  normal saves, no fast forward, no savestates and no game-memory edits.
- Keep failures, partial input steps and incidental native changes. Stop and
  clean up only owned processes when a branch completes.
- This block covers the early learning/use and single-character sword exchange
  cases. Participant removal, multi-character gear exchange, accessories,
  discounted MP, later characters, broader growth and complete behavior-family
  closure remain separate work.

## Completion

All four direct routes, all four actual return legs and both new native controls
are complete. The [results and qualifications](../../docs/implementation/early-party-runtime-validation.md)
record 34 normal-save/fresh-reload pairs, five supplemental initial-load
comparisons, independent reviews and the missing direct SNES Cyclone announcement
image. The behavior matrix retains the broader open families. Owned runtimes
were stopped and the block was published. The subsequent
[strength block](character-boost-transport.md) has its own acceptance record.

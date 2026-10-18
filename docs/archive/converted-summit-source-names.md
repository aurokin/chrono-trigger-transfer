# Converted summit source names

Part of the converted summit return work. The summit contract and the story-crossing
profiles were retired on October 17, 2026 and replaced by the campaign profiles.

October 10, 2026. Offline ancestry findings and a stopped DS menu observation;
no name repair, converter change or gameplay acceptance.

The converted DS summit branch's source contains a blank Crono name and Lucca
spelled as three ASCII spaces followed by `ca`. The menu's blank and `ca`
labels match those saved values. Earlier notes calling the names an incomplete
preview used the wrong expected spellings; they do not prove a rendering delay.

| Character | DS text bytes within the 16-byte field | Canonical name |
|---|---|---|
| Crono | `20 20 20 20 20 00 00 00 00 00` | empty string |
| Marle | `4D 61 72 6C 65 00 00 00 00 00` | `Marle` |
| Lucca | `20 20 20 63 61 00 00 00 00 00` | three spaces + `ca` |

All 112 character-name bytes match the Tata DS conversion output, its first
game-written save, the prepared count-52 source and the DS snapshot stopped at
frame 5750. The immediate SNES return source already has the same canonical
spellings, and its recorded name plan carries them into DS.

The archived [nine-hop story chain](../implementation/story-chain-validation.md)
also preserves those seven canonical character names in every recorded
source/output pair. All 27 source, output and frozen-source hashes were checked;
each frozen source matches its conversion source. The earliest examined H1
seed, `S-2300.srm` (SHA256
`c553e5592618c52f60cf6878bf34ce8203f892dc1226acc6bd02180ccfd8263d`),
already contains the unusual spellings. Their creation before that seed remains
untraced. This evidence does not classify them as corruption or establish game
default-name behavior for other buffers.

The ignored original findings are retained under
`local-data/runtime-probe/native-denadoro-summit-20261008/audit/`:

- `ds-A-prepared52-08e-item-Crono-target-navigation-primary-review-v1.json`
  (SHA256 `57d7e65e51a58bbcc07261583a0ee081abf3253ce5d76e310ffd8e255c89358a`)
  binds the selected-slot bytes, immediate conversion plan and original DS
  target-navigation instructions.
- `root-20261010-1335-A-story-chain-source-name-ancestry-review.json`
  (SHA256 `8c775a496d6a319070621f20915b57a34d3fcc4c6a91bf3b54d6019f40320df4`)
  binds the nine recorded conversion pairs and their frozen sources.

A recipient check may accept the exact saved blank spelling only alongside
the correct portrait, native character slot, candidate index and resources.
This is not a general missing-name waiver. Navigation, item use, native stock
debit, healing and saved-state copyback require separate observations; the
frame-5750 snapshot establishes none of those effects.

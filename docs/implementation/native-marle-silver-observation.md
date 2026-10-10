# Native Marle Silver Earring observation — October 10, 2026

[Evidence guide](evidence-guide.md) · [Character behavior matrix](../../data/character_behavior_matrix.json)

This is a bounded SNES equip observation. It does not close the Marle experiment
or extend the advertised Crono transport scenario. Healing, removal, re-equip,
normal saves, fresh reloads, DS Marle and converted gameplay remain unverified.

The native source is slot1 of `snes-native-start.srm`, SHA-256
`1be3030e52cc2da7c88500c0f921fa99c8b8d38e69cae1deee5ce9ec02f36c42`.
It matches the earlier native Denadoro campaign source and contains one naturally
acquired Silver Earring. Marle is level14 with base/current HP214 and Ribbon.
The frozen preflight predicts effective HP267, unchanged current HP, Hit11 and
Attack20 after replacing Ribbon with Silver Earring.

At frame974 the actual chooser selected Silver Earring. ONE ordinary A4 ended
at978 with these measured results:

| Field | Before | After |
|---|---:|---:|
| Current HP | 214 | 214 |
| Base maximum HP | 214 | 214 |
| Effective maximum HP | 214 | 267 |
| Accessory | Ribbon `96` | Silver Earring `A0` |
| Hit | 13 | 11 |
| Attack | 22 | 20 |

Only five bytes of the complete560-byte character block changed, all in
Marle's record. The other555 bytes and eight other mapped nonlocal regions
held exactly. The512-byte bag changed only at21,22,277,278: Silver's slot21
and quantity were cleared, and Ribbon was added at previously empty22 with
quantity1. Counts summed across the bag and all seven equipped accessories
are conserved; the other508 bag bytes held.

The original bag prediction expected Ribbon to replace Silver in slot21.
That guard failed and remains negative. No scheduled next input ran under that
failed scope. A distinct ONE NONE30 scope used the actual978 state and held
all eleven captured regions at1008. This independently observed settlement
does not relabel the earlier guard as passed. Raw observations, actual images,
negative closure and source hashes are bound in the matrix.

Later read-only menu navigation held all ten mapped nonlocal regions through
2164. ONE A4 on visibly selected Mid Tonic26 and, after a distinct cancel and
navigation approach, ONE A4 on first Tonic21 each left no visible character
target selector after passive rendering. No item was consumed or HP restored.
Crono262/262, Marle214/214 and Lucca250/250 are all at their base maxima, while
Marle's effective maximum is267. Whether item eligibility uses a different
maximum or another admission condition is unresolved; these observations do
not establish a cause, rejected physical input or item-use behavior.

The runtime used the existing owned SNES harness, full paused raw doubles and
separate actual-image review before dependent inputs. The pinned Snes9x core
identity is recorded separately. There were no RAM writes, save states, normal
saves, converter writes or new profile ownership in this observation. Raw game
payloads and runtime logs remain under ignored `local-data/`.

# Native Marle Silver Earring observation — October 10, 2026

[Evidence guide](evidence-guide.md) · [Character behavior matrix](../../data/character_behavior_matrix.json)

The native SNES Marle cycle now includes equip, healing, removal, re-equip,
normal Save #30 and a fresh-process reload. This second-wearer result does not
close the Marle transport experiment or extend the advertised Crono scenario.
Native DS equip and settlement are also observed. The rest of the DS cycle,
both direct conversions and actual game-written returns remain open.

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

Earlier single confirmations on Mid Tonic and Tonic left no visible recipient
selector and consumed nothing. A distinct second confirmation on the same
Tonic row opened the selector at2168; ordinary navigation selected Marle at2202.
These later observations supersede the earlier item-eligibility hypothesis.
They do not establish an executed instruction path or physical-input cause.

The first Tonic confirmation at2206 changed HP214→264 while stock remained21.
The prediction that HP and stock would change together failed and remains
negative; its scheduled next input did not run. A separately qualified passive
60 frames reached2266 with HP264 and stock20. The second Tonic reached HP267
and, after its separately observed render, stock19 at2330. Across both uses,
only two character HP bytes and one bag quantity byte changed; base HP214,
MP and the eight other mapped nonlocal regions held.

Ordinary equipment confirmation restored Ribbon at2682: current/effective HP
clamped267→214, Hit11→13 and Attack20→22. Exactly seven character bytes and
four bag bytes changed; the other553 character and508 bag bytes held. The
separate passive observation at2712 held that result. Re-equipping Silver at2784
retained current HP214, restored effective HP267, Hit11 and Attack20, with the
original five-character/four-bag exchange. At2814 the complete character block
matched the first settled equip; inventory differed only by the two used Tonics.

The normal save menu wrote Save #30 at3094; its rendered panel was observed
at3274 before flushing the owned save. The frozen8192-byte file has SHA-256
`7ad8fbeedf4874432062b56d0907fc9f6cbe16ead852c29b343ee632ad564f43`.
All ten mapped regions matched RAM exactly, its selected checksum was valid,
and the other two slots were unchanged. A distinct fresh process loaded that
file through the title menu and reached the ordinary mountain field at604.
All ten mapped regions again matched exactly, including all560 character and
512 inventory bytes. Marle retained HP214/267, base214, MP38, Silver Earring,
Hit11 and Attack20; Tonic stock remained19. No location exception was used.

The fresh process's initial frame-zero screenshot produced no PNG. That failed
attempt remains recorded. A distinct, previously qualified neutral startup
render preceded the title/load inputs; no screenshot retry or input replay was
used. The menu-cycle and save/reload closures are bound separately in the matrix.

The runtime used the existing owned SNES harness, full paused raw doubles and
separate actual-image review before dependent inputs. The pinned Snes9x core
identity is recorded separately. There were no RAM writes, save states,
converter writes or new profile ownership in this observation. Growth under
the accessory, Gold Earring, near-cap bases and other wearers remain open. Raw game
payloads and runtime logs remain under ignored `local-data/`.

## Native DS equip and settlement

The native DS source is slot1 of `ds-native-start.sav`, SHA-256
`113674422326f741fde00cebd4af41c5f533a0dc624ab3199e8cb2054dfdd6d8`.
A distinct source qualification at2030 followed actual title/load interaction
and reached the 600 A.D. world map. All eleven mapped regions matched the source
except exactly the eight opaque character bytes cleared in the earlier native
load of this same source. The strict byte comparison remains negative; its
eight differences were individually matched, and all seven decoded characters
independently equal the source. The additional180-byte key buffer matches the
earlier native load exactly. No general character-byte mask was introduced.

The actual Marle chooser at2440 selected Silver Earring, displaying the predicted
maximum HP214→267, Accuracy13→11 and Attack10→9. One A8 equipped it at2448;
the separately observed NONE30 settled at2478. Current HP188, base maximum214
and MP27/38 stayed unchanged. Exactly five bytes in Marle's96-byte record changed
in the full672-byte block. The full1388-byte inventory changed only at804: the
Silver record `0C300100` became Ribbon `02300100`, preserving count1 and the
opaque fourth byte. The other ten captured regions held exactly. This matches
the declared derived-stat rule and conserves bag-plus-equipped accessories.

The original title macro stopped at an unknown black screen1170. A separate
menu phase also preserves a view-order deviation at1605; its remaining inputs
were unrun. Neither scope was relabeled passed. A new current-state source
qualification at2030 preceded this equipment trial. Their closures, raw equip
observations and personally reviewed images are bound in the matrix.

This DS result covers equip and settlement only. Healing, removal, re-equip,
normal saving, fresh reload and converted acceptance remain unverified. It
adds no converter writes or capability ownership.

# M42 small fixes and complete corpus returns

November 15, 2026; base `3cba439`. [Machine evidence](../../data/m42_small_validation.json).
Private reproductions: main-checkout `local-data/runtime-probe/audit-20261115/fix-small/`.

**Late Extras movies repaired.** DS slot `20AD` now ORs bit 0 from shared event
`EF&10` and bit 1 at counter `CF` or later; all other bits remain history.
Movie 8's transition table at `021151AE` matches map `0F3→1B0`; Atel 163
`obj10.fn4..7`, offset `079B`, sets `EF&10` before the first warp at `07A2`.
Naming/owning the Epoch alone does not prove departure. Movie 9's text table
`021151E4` matches map `1A7`, text `C3` (Atel 230 `obj14.fn0`, `0F9C`, Ocean
Palace); `CF` is the qualified post-scene save counter. No intermediate in-scene
save instant is qualified. The movie setter `0202DBB0` only sets bits.
All 82 native DS manifest entries (61 first-cycle, 21 NG+) contain every derived
bit; blank-history first-cycle results match exactly, and existing native history
never changes. Tests cover counter/flag independence, OR history and sidecar merge.

The paired census checks every slot byte against converted SNES partners on the
earliest DS template, excluding actual planned write offsets. Its 895 residual
positions are **unwritten**, not necessarily semantically unowned: many are shared
events whose source already equals the template but differs from the native DS
route. The JSON lists every offset, disagreement count and within-counter agreement.
Agreement at sparsely sampled counters does not establish a rule. Residual families:
locals; route-specific events; engine/menu cursors; elemental-defense cache bytes;
names, timers/configuration; minimap/area/music/item/bestiary history; world/warp
latches; Blackbird `2137`; late script `2167`; language. Registry setters record
visits, sounds, acquired items and battles, so counter alone cannot reproduce them.
`2167` bit 1 (nine pairs) remains unresolved: the earlier script audit finds a
map `130` setter and map `12E`/engine readers, plus a separate map `1A7` bit-7
setter. No shared predicate is proved. No speculative writes were added.

**Campaign reports no longer apply retired admission.** `governing_check` is
`campaign`; delta status is `not_applicable`, verdict null, and event rejection
reasons absent. The conversion plan governs success/refusal. Stage-0 diagnostics
retain their existing contract. CLI summary uses the outcome/issues, and browser
`web._summary` reads `outcome_summary`; neither reads the retired delta verdict.
Schema and absent/valid/unreadable-ancestor regressions cover the new report shape.
The exact retained `return-6f.report.json` inputs/sidecar now convert with CLI exit 0
and delta verdict null; hashes and report details are in JSON.
No CLI or browser source edits were needed.

**Reload residuals are not eight character fields.** Relative to the seven-record
character span at slot `45C`, offsets `7,26,27,94,95` are Crono's padding
`+07,+1A,+1B,+5E,+5F`; `103,122,123` are Marle's `+07,+1A,+1B` (stride `60`).
ARM9 struct copy `0202D578..0202D76C` skips those offsets; serializer call
`0202CECC` and loader call `0202D958` use it for all seven records. It does not
explicitly clear them. All 82 native DS entries already have nonzero values at
these eight positions. Converted output retains **DS template padding**, not SNES
character data. Zeroing it would add ownership to match one live initialization,
not native saved bytes; no normalization was added. Existing native reload
fixtures also record these differences. Locals (`28..227`, game+4) are copied on
load and then scripts update them; their full per-byte meanings remain unknown.
Field entry rewrites the tertiary tuple (overlay 0 `02100884`, event op DC).
Native Hall controls already show locals/tertiary residuals. See
[runtime reload](runtime-reload-validation.md) and the [tuple trace](../research/story-stage2-plan.md).
These findings do not authorize masking arbitrary future reload differences.

**Full round trip:** 212 manifest entries = 200 distinct file/slot/platform inputs.
All 119 distinct SNES and 78 distinct DS convertible slots pass onto the earliest
template and back through a serialized, parsed restoration document. Events,
three locations, roster/joined, canonical characters/techs, gold, bag/key contents
and occupied order, and masked shared options return exactly. Raw residuals are
bag holes/storage packing, SNES subsecond frames, and one overflow timer normalized
to `99:59:59`; JSON lists every affected slot and offset. The original 117/77
converted counts rise by Enhasa finalbattle SNES slots 1/3 and gamefaqs18311 DS,
qualified by FIX-CORE-3. The three malformed gamefaqs18394 DS slots still refuse.
Twelve manifest aliases explain 212 versus 200; no new corpus sources were added.

Five release freezes changed, only absolute `20D5` (slot `20AD`) and checksum `28`:
Ocean Palace `00→01`, Crono Gone/Time Egg/Side Quests 1/Lavos `00→03`. Old behavior
reproduces every old hash; JSON gives exact old/new hashes and byte differences.
Release check: **1,040 pass, complete**. T0 results are recorded in JSON.
No new emulator play, browser rendering, or full script-local semantic proof.

# M49 — browser page, Two Sides

November 16, 2026, base `9c22aeb`, engine 1.1.0. The old page, mock engine and help page are
replaced by one page built on [the browser engine API](web-page.md); design notes and the
page-authored copy table are in `web/DESIGN.md`. [Machine record](../../data/m49_page_validation.json)
has every hash, flow, harness scenario and result. The page was served from the
`scripts/build_web.py` output on 127.0.0.1 and driven with Playwright in Chromium (headless shell
1243), Firefox 1543 and WebKit 2359. Private saves stayed under `local-data/`.

## Inputs (names and hashes in the record)

The inputs were corpus points `fair_pre` (`baseline.srm`, `native-pre-fair.sav`), `gamefaqs22851_s1`,
`enhasa_finalbattle_s3` and `gamefaqs18394_s1`. Also used: the M43 Sanctum save
(`sanctum-village-saved.sav`), the Japanese SFC opening (`kana-opening.srm`), a non-save text file,
the labelled bad DeSmuME footer, and a wrong-direction restoration file from the final-pass cases.

## Checked

- **Byte parity, 27 of 27 equal.** In each of the three browsers, the page's downloaded save and
  restoration file equal what `ct-convert` writes with the same inputs, slots and options. Flows:
  SNES→DS; DS→SNES with DS-only losses; the return to DS with the restoration file from that step
  (47 values restored, nothing left behind); SNES version Japan and USA; New Game+ unlock taken
  and not taken; keep-destination-story; SNES slot 3 into DS slot 2.
- **Refusals with the real engine.** DS-only area and damaged bag are shown beside the slot
  (see the engine problem below). Unreadable file and bad `.dsv` show the inspection error on the
  side they were chosen for. Two SNES files show the engine's `same_platform` refusal on the DS
  side. A wrong-direction restoration file is refused beside the restoration file, with choose and
  remove controls. Kana names raise the DS version question on the DS side.
- **Documented JSON.** With `engine.js` replaced by a stub (route interception only), all 20
  refusal kinds render their message and next step verbatim. That covers every browser kind, the
  four CLI-only kinds (no controls) and an unknown kind (text only). Each sits next to its slot,
  question or restoration file, or takes Convert's place. The success scenarios render their
  actions and notes: SNES version, New Game+ offer and taken, kana loss, return with restoration, an unknown
  warning action, and the `ds_gates` note.
- **Accessibility.** axe-core (WCAG 2.0–2.2 A and AA) found 0 violations on 6 states × 1280/390 px ×
  light/dark in Chromium and in Firefox (48 runs). axe left some contrast checks undecided (text over
  overlapping layers); the computed token pairs are 5.4:1 or better for text and 3:1 or better for edges. A complete conversion by
  keyboard alone passed in all three engines, every focus stop outlined. There is no horizontal
  overflow at 640 px and 320 px (200% and 400% zoom). Forced colours keep slot state by outline
  shape. Reduced motion leaves no running animation.
- **Network.** The only origins were the page's own and `cdn.jsdelivr.net/pyodide/v314.0.7/full`.
  Fonts are self-hosted: Barlow Condensed 700 and Source Sans 3, renamed Sides Sans as its reserved
  font name requires, about 45 KB in total.
- **Drag and drop.** Synthetic drop events carrying the real files place each file on its own side
  in all three engines.

## Engine problems found

1. `convert(…, {preview: true})` **rejects** with `KeyError: 'detail'` (`saveconv/web.py`, line 584)
   for a source refused as `ds_only_area` or `damaged_bag`. With `preview: false` it resolves the
   documented refusal. The page does not run a preview when the selected slot's inspection check
   is already false. It shows that check's text instead, which has no `nextStep`.
2. The in-game load instruction exists only as the last line of `text`; the page takes the line
   that starts with "Load slot".
3. Warnings carry no subject, so a warning without an action cannot be placed beside what it is
   about; the page shows such warnings above Convert.

## Not checked

Real phones and tablets, Safari itself, screen readers, Windows font fallback, dragging from a real
file manager, first-load time, and axe in WebKit. An empty source slot is not reachable in the page
(empty and invalid slots are not selectable); its refusal was rendered only from JSON.
`scripts/leak_scan.py` flags the two font files as `high-entropy-binary` (exit 1); the scanner was
not changed.

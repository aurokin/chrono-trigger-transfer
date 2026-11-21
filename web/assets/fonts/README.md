# Fonts

Both families are licensed under the SIL Open Font License 1.1; the licence texts are beside them.

| File | Family in CSS | Source | Changes |
|---|---|---|---|
| `jersey15.woff2` | Jersey 15 | `Jersey15-Regular.ttf` from github.com/google/fonts (`ofl/jersey15`) | Subset to Latin, Latin-1, Œ œ and common punctuation (U+0020–007E, U+00A0–00FF, U+0152–0153, U+2013–2014, U+2018–2019, U+201C–201D, U+2022, U+2026); WOFF2. About 14 KB. |
| `sides-sans.woff2` | Sides Sans | `SourceSans3[wght].ttf` from github.com/google/fonts (`ofl/sourcesans3`) | Subset as above, weight axis limited to 400–700, WOFF2, and renamed. About 25 KB. |

Jersey 15 is a pixel face drawn on a grid of 27 pixels to the em (1350 units, 50 units to a
pixel), so it is set only at 27 px or 54 px, where each of its pixels covers whole screen pixels.
It has no reserved font name. It has no arrows; the wire label's "→" comes from the next font in
the stack.

Source Sans 3 reserves the font name "Source" (Adobe). A subset is a Modified Version under the
licence, so this file is renamed "Sides Sans" and must not be called Source Sans. Characters
outside the subsets, such as Japanese names, fall back to system fonts.

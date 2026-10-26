"""Retail Japanese SFC name glyphs, traced from FF:2060/6860 and FF:C7D6.

The naming keyboard has two 96-byte pages. Voiced kana occupy one glyph;
FF is the blank. FD/FE are the two default Magus glyphs. See M36 evidence.
"""

from typing import Literal

SnesVersion = Literal["usa", "japan"]

# Unicode spellings of the native single-byte glyphs; no transliteration.
_ROWS = {
    0x40: "バばビびブぶベべボぼガがギぎグぐ",
    0x50: "ゲげゴごザざジじズずゼぜゾぞダだ",
    0x60: "ヂぢヅづデでドどヴパぱピぴプぷペ",
    0x80: "ハはヒひフふヘへホほカかキきクく",
    0x90: "ケけコこサさシしスすセせソそタた",
    0xA0: "チちツつテてトとウうアあイいエえ",
    0xB0: "オおナなニにヌぬネねノのマまミみ",
    0xC0: "ヤやユゆヨよワわンんヲをッっャゃ",
    0xD0: "ムむメめモもラらリりルるレれロろ",
    0xE0: "ュゅョょァーィ゛ゥ!ェ?ォ/「」",
}
DECODE = {base + index: char for base, row in _ROWS.items() for index, char in enumerate(row)}
DECODE.update(
    {
        0x70: "ぺ",
        0x71: "ポ",
        0x72: "ぽ",
        0xF0: "゜",
        0xF9: "、",
        0xFB: ":",
        0xFC: "\uff5e",
        0xFD: "魔",
        0xFE: "王",
        0xFF: " ",
    }
)
DECODE.update({0x73 + index: str(index) for index in range(10)})
ENCODE = {char: code for code, char in DECODE.items()}

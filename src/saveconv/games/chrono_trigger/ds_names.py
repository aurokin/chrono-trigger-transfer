"""USA/EU/JP DS names: Shift_JIS plus the native French keyboard's glyph codes.

The renderer maps 8502..8530 through system.msg row 6. These are game codes,
not Shift_JIS extensions. See data/ds_french_name_validation.json for the trace.
"""

from __future__ import annotations

from typing import Final

NAME_FIELD_LENGTH: Final = 16
FRENCH_LETTERS: Final = "ÀÁÂÄÇÈÉÊËÌÍÎÏÑÒÓÔÖÙÚÛÜßàáâäçèéêëìíîïñòóôöùúûüŒœ"
_FRENCH_ENCODE = {letter: bytes((0x85, index + 2))
                  for index, letter in enumerate(FRENCH_LETTERS)}


def decode_name(raw: bytes) -> str:
    """Decode at character boundaries so a Shift_JIS trail byte cannot start a code."""
    text: list[str] = []
    offset = 0
    raw = raw.split(b"\x00", 1)[0]
    while offset < len(raw):
        lead = raw[offset]
        width = 2 if 0x81 <= lead <= 0x9F or 0xE0 <= lead <= 0xFC else 1
        code = raw[offset : offset + width]
        if len(code) == 2 and lead == 0x85 and 2 <= code[1] <= 0x30:
            text.append(FRENCH_LETTERS[code[1] - 2])
        else:
            text.append(code.decode("shift_jis", errors="replace"))
        offset += width
    name = "".join(text)
    return name if name.strip(" ") else ""


def encode_name(name: str) -> bytes:
    """Return native name bytes; field capacity and padding belong to the caller."""
    return b"".join(_FRENCH_ENCODE[letter] if letter in _FRENCH_ENCODE
                    else letter.encode("shift_jis") for letter in name)

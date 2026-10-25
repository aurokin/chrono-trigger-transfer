"""Native French keyboard codes and conservative mixed-name decoding."""

from __future__ import annotations

import pytest

from saveconv.games.chrono_trigger.ds_names import decode_name, encode_name


@pytest.mark.parametrize(
    ("raw", "text"),
    [
        ("85028503850485058506", "ÀÁÂÄÇ"),
        ("850785088509850a850b850c", "ÈÉÊËÌÍ"),
        ("850d850e850f85108511", "ÎÏÑÒÓ"),
        ("8512851385148515851685178518", "ÔÖÙÚÛÜß"),
        ("8519851a851b851c851d851e851f85208521", "àáâäçèéêë"),
        ("85228523852485258526852785288529852a", "ìíîïñòóôö"),
        ("852b852c852d852e852f8530", "ùúûüŒœ"),
        ("8285824f851f", "\uff45\uff10é"),
    ],
)
def test_french_renderer_glyphs_round_trip(raw: str, text: str) -> None:
    assert decode_name(bytes.fromhex(raw)) == text
    assert encode_name(text) == bytes.fromhex(raw)


@pytest.mark.parametrize(
    ("raw", "text"),
    [(b"", ""), (b"    \0ignored", ""), (b" A ", " A "),
     (b"\x82\x85\x02", "\uff45\x02"), (b"\x85", "\ufffd"),
     (b"\x85\x31", "\ufffd1"), (b"Hero\0\x85\x1f", "Hero")],
)
def test_name_boundaries_and_unknown_codes(raw: bytes, text: str) -> None:
    assert decode_name(raw) == text


def test_unsupported_unicode_stays_an_encoding_error() -> None:
    with pytest.raises(UnicodeEncodeError):
        encode_name("😀")

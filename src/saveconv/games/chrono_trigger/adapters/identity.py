"""Conservative name-encoding clues, never a claim to identify a cartridge region.

All examined DS ROMs contain Japanese and Latin default names. Neither their
shared save markers nor a language choice proves region. Compatible-looking
names likewise cannot rule out a different region, a re-release or a ROM hack.
"""

VERSION_WARNING_PREFIX = "Version check:"
VALIDATED_VERSIONS = "Only Chrono Trigger (USA) SNES and (USA/Europe) (En,Fr) DS are validated."


def name_warning(detail: str) -> str:
    return f"{VERSION_WARNING_PREFIX} {detail}. {VALIDATED_VERSIONS} Save region is unconfirmed."


def has_japanese_script(text: str) -> bool:
    """Recognize kana and kanji without flagging native full-width Latin names."""

    return any(
        "\u3040" <= char <= "\u30ff"
        or "\u4e00" <= char <= "\u9fff"
        or "\uff66" <= char <= "\uff9f"
        for char in text
    )

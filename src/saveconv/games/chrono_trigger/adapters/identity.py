"""Conservative name-encoding clues, never a claim to identify a cartridge region.

All examined DS ROMs contain Japanese and Latin default names. Neither their
shared save markers nor a language choice proves region. Compatible-looking
names likewise cannot rule out a different region, a re-release or a ROM hack.
"""

VERSION_WARNING_PREFIX = "Version check:"
VALIDATED_VERSIONS = (
    "Validated games: Chrono Trigger (USA/Japan) SNES/Super Famicom; "
    "(USA/Europe) (En,Fr) and (Japan) (En,Ja) DS."
)


def name_warning(detail: str) -> str:
    return f"{VERSION_WARNING_PREFIX} {detail}. {VALIDATED_VERSIONS} Save region is unconfirmed."

"""Register transported learned techs in the DS Extras (Dojo) tech list.

The DS keeps a 120-bit registry of learned techs that the title-screen Extras
Dojo reads. The game sets bits only when a tech is learned or a member joins
(producers in data/ds_only_state_findings.json), so techs learned on SNES stay
listed as "???" after conversion. This pass adds the bits that the game's rule
derives from the output's learned masks and joined mask, OR-ed with the
template's registry. It never clears a bit.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import Final, cast

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr

_REGISTRY_FIELD: Final[str] = "canonical.techs.ds_tech_registry"


def derive_tech_registry(
    single_masks: Sequence[int],
    dual_masks: Sequence[int],
    triple_masks: Sequence[int],
    joined_mask: int,
) -> bytes:
    """Apply the game's producer rule; bit ``i`` is ``1 << (i & 7)`` of byte ``i >> 3``.

    Single tech ``j`` (MSB first) of joined character ``c`` is bit ``8c + j``,
    dual group ``g`` bit ``j`` (MSB first) is ``56 + 3g + j`` and triple group
    ``g`` is ``101 + g``.
    """

    bits = [
        *(
            8 * character + j
            for character, mask in enumerate(single_masks)
            if joined_mask & (0x80 >> character)
            for j in range(8)
            if mask & (0x80 >> j)
        ),
        *(
            56 + 3 * group + j
            for group, mask in enumerate(dual_masks)
            for j in range(3)
            if mask & (0x80 >> j)
        ),
        *(101 + group for group, mask in enumerate(triple_masks) if mask & 0x80),
    ]
    registry = bytearray(ds.TECH_REGISTRY_SIZE)
    for bit in bits:
        registry[bit >> 3] |= 1 << (bit & 7)
    return bytes(registry)


def _without_registry(writes: Sequence[PatchWrite]) -> tuple[PatchWrite, ...]:
    """The writes without an earlier run's registry writes, once the only write over the
    joined mask ``0x0D41`` is checked to be the 1-byte write the derivation reads."""

    joined = [w for w in writes if w.offset <= ds.JOINED_MASK_OFFSET < w.offset + w.length]
    if len(joined) > 1 or any(write.length != 1 for write in joined):
        raise ValueError(f"the joined mask 0x0D41 takes at most one 1-byte write: {joined}")
    return tuple(write for write in writes if not write.field.startswith(_REGISTRY_FIELD))


def apply_tech_registry(plan: ConversionPlan, *, target: object) -> ConversionPlan:
    """Add registry writes for a DS plan that transports learned tech masks.

    Runs last in ``build_profiled_plan``, after the checkpoint and household
    passes, so a checkpoint's joined mask counts. Sidecar restoration runs later
    in the direction and writes neither the masks nor the joined mask ``0x0D41``.
    The story crossing writes the joined mask on Robo's join and re-runs this: a
    re-run drops the registry writes of an earlier run before deriving, so it is
    idempotent. Plans that preserve the template's techs are returned unchanged.
    """

    if plan.meta.target_format != "ds-raw":
        return plan
    kept = _without_registry(plan.writes)
    written = {write.offset: write.value_preview for write in kept if write.length == 1}
    if ds.TECH_SINGLE_MASKS_OFFSET not in written:
        return plan
    assert isinstance(target, ChronoTriggerIr)
    native = target.native["source"]["format_specific"]

    def output(offset: int, count: int) -> list[int]:
        return [cast(int, written[offset + index]) for index in range(count)]

    derived = derive_tech_registry(
        output(ds.TECH_SINGLE_MASKS_OFFSET, 7),
        output(ds.TECH_DUAL_MASKS_OFFSET, 15),
        output(ds.TECH_TRIPLE_MASKS_OFFSET, 15),
        cast(int, written.get(ds.JOINED_MASK_OFFSET, native["joined_mask"])),
    )
    template = cast(list[int], native["tech_registry"])
    writes = tuple(
        PatchWrite(
            space="slot",
            field=f"{_REGISTRY_FIELD}[{index}]",
            offset=ds.TECH_REGISTRY_OFFSET + index,
            length=1,
            encoding="u8",
            planner="characters",
            value_preview=old | new,
        )
        for index, (old, new) in enumerate(zip(template, derived, strict=True))
        if old | new != old
    )
    return replace(plan, writes=(*kept, *writes))

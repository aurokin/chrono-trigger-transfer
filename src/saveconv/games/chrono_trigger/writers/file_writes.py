"""Narrow file-level write contract shared by the two target writers."""

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite
from saveconv.games.chrono_trigger.adapters.ds_settings import TITLE_GATE_OFFSET
from saveconv.games.chrono_trigger.planners.title_unlock import SNES_TITLE_GATE, TITLE_GROUP


def validate_file_write(write: PatchWrite, plan: ConversionPlan) -> None:
    """Only the opt-in title group can set its platform's one native gate byte."""

    offset, value = (
        (TITLE_GATE_OFFSET, 1) if plan.meta.target_format == "ds-raw" else (SNES_TITLE_GATE, 0xFF)
    )
    if (
        TITLE_GROUP not in plan.owned_field_groups
        or (write.field, write.planner, write.offset, write.length, write.encoding)
        != (TITLE_GROUP, TITLE_GROUP, offset, 1, "u8")
        or type(write.value_preview) is not int
        or write.value_preview != value
    ):
        raise ValueError("unsupported file write: only the owned title_unlock gate byte is allowed")

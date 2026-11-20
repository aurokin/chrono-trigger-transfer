"""Expose selected-input version clues in CLI and browser conversion reports."""

from saveconv.core.plans.report import ConversionReport, with_input_warnings
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, classify_dsv_candidate
from saveconv.games.chrono_trigger.adapters.identity import VERSION_WARNING_PREFIX
from saveconv.games.chrono_trigger.snes_japanese import SnesVersion


def selected_identity_warnings(
    raw: bytes,
    fmt: str,
    slot: int | None,
    role: str,
    snes_version: SnesVersion | None = "usa",
    detected: bool = False,
) -> tuple[str, ...]:
    """Return encoding clues for one selected input slot.

    ``detected`` means the SNES version was not given and the names read in one version only.
    """

    if slot is None:
        return ()
    if fmt == "snes-raw":
        adapter = snes.SnesSaveAdapter(version=snes_version or "usa")
        save = adapter.parse(raw)
        if snes.is_empty_slot(save.slots[slot].data):
            return ()
        ir = adapter.extract_ir(save, slot)
    else:
        # Normalize wrappers; conversion callers have already admitted the selected slot.
        if classify_dsv_candidate(raw) == "valid_dsv":
            raw = DsDsvAdapter().unwrap(raw)
        ds_adapter = ds.DsSaveAdapter()
        save = ds_adapter.parse(raw)
        ir = ds_adapter.extract_ir(save, slot)
    warnings = tuple(
        warning.replace(
            VERSION_WARNING_PREFIX, f"{VERSION_WARNING_PREFIX} {role} slot {slot + 1}:", 1
        )
        for warning in ir.meta["warnings"]
        if warning.startswith(VERSION_WARNING_PREFIX)
    )
    if fmt == "snes-raw" and snes_version is None:
        assumption = (
            f"{VERSION_WARNING_PREFIX} {role} slot {slot + 1}: "
            "SNES name encoding defaults to USA, because a save file does not record its "
            "region. For a Japanese Super Famicom save, add --snes-version japan."
        )
        return (*warnings, assumption)
    if fmt == "snes-raw" and detected:
        return (
            *warnings,
            f"{VERSION_WARNING_PREFIX} {role} slot {slot + 1}: "
            f"SNES names read fully only as {snes_version}; that version is used.",
        )
    return warnings


def report_input_identity(
    report: ConversionReport,
    source: bytes,
    template: bytes,
    *,
    snes_version: SnesVersion | None = "usa",
    detected: bool = False,
) -> ConversionReport:
    """Inspect the selected source and destination, never unrelated save slots."""

    warnings = selected_identity_warnings(
        source,
        report.meta.source_format,
        report.meta.source_slot,
        "source",
        snes_version,
        detected,
    )
    warnings += selected_identity_warnings(
        template,
        report.meta.target_format,
        report.meta.target_slot,
        "destination",
        snes_version,
        detected,
    )
    return with_input_warnings(report, warnings)

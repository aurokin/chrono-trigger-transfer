"""Expose selected-input version clues in CLI and browser conversion reports."""

from saveconv.core.plans.report import ConversionReport, with_input_warnings
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, classify_dsv_candidate
from saveconv.games.chrono_trigger.adapters.identity import VERSION_WARNING_PREFIX


def selected_identity_warnings(
    raw: bytes, fmt: str, slot: int | None, role: str
) -> tuple[str, ...]:
    """Return encoding clues for one selected input slot."""

    if slot is None:
        return ()
    if fmt == "snes-raw":
        adapter = snes.SnesSaveAdapter()
        ir = adapter.extract_ir(adapter.parse(raw), slot)
    else:
        # Match forward-template normalization, including raw cookie false positives.
        if classify_dsv_candidate(raw) == "valid_dsv":
            raw = DsDsvAdapter().unwrap(raw)
        ds_adapter = ds.DsSaveAdapter()
        ir = ds_adapter.extract_ir(ds_adapter.parse(raw), slot)
    return tuple(
        warning.replace(
            VERSION_WARNING_PREFIX, f"{VERSION_WARNING_PREFIX} {role} slot {slot + 1}:", 1
        )
        for warning in ir.meta["warnings"]
        if warning.startswith(VERSION_WARNING_PREFIX)
    )


def report_input_identity(
    report: ConversionReport, source: bytes, template: bytes | None = None
) -> ConversionReport:
    """Inspect the selected source and destination, never unrelated save slots."""

    warnings = selected_identity_warnings(
        source, report.meta.source_format, report.meta.source_slot, "source"
    )
    if template is not None:
        warnings += selected_identity_warnings(
            template, report.meta.target_format, report.meta.target_slot, "destination"
        )
    return with_input_warnings(report, warnings)

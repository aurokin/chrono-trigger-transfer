"""Portable, structured player reports for page consumers and return trips."""

import json
from dataclasses import replace
from importlib.metadata import version
from typing import cast

from saveconv.cli_sidecar import SidecarInput
from saveconv.core.plans.conversion_plan import PlanLoss, PlanMeta, SidecarCapture
from saveconv.core.plans.report import ConversionReport, FileProvenance
from saveconv.player_result import PLAYER_KINDS, build_result, refused_result
from saveconv.player_summary import build_player_summary


def test_grouped_item_losses_keep_quantities_without_duplicate_rows() -> None:
    report = ConversionReport(
        status="ok",
        meta=PlanMeta("chrono-trigger", "ds-raw", "snes-raw", "chrono_trigger.snes.campaign", 0, 0),
        mapped_fields=(),
        losses=(
            PlanLoss("canonical.inventory.ds_only[0x201B]", "lossy", "cannot carry", 2),
            PlanLoss("canonical.inventory.ds_only[0x201C]", "lossy", "cannot carry", {"count": 3}),
            PlanLoss("canonical.inventory.ds_only[0x201B]", "lossy", "cannot carry", 2),
        ),
    )
    summary = build_player_summary(report, SidecarInput(), False)
    result = build_result(report, summary, False, "continued.srm", "raw")
    losses = cast(list[dict[str, object]], result["losses"])
    assert len(losses) == 1
    assert losses[0]["kind"] == "ds_only_item"
    assert losses[0]["restorable"] is False
    items = cast(list[dict[str, object]], losses[0]["items"])
    assert [(i["id"], i["count"]) for i in items] == [(0x201B, 4), (0x201C, 3)]
    assert all(i["name"] for i in items)
    assert summary["losses"] != result["losses"]
    assert build_result(report, summary, False, "continued.srm", "raw")["losses"] == losses


def test_report_preserves_relative_paths_and_redacts_absolute_paths_on_both_platforms() -> None:
    report = ConversionReport(
        status="ok",
        meta=PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "chrono_trigger.ds.default", 0, 0),
        mapped_fields=(),
        source_file=FileProvenance("saves/source.srm", "a" * 64),
        template_file=FileProvenance(r"C:\Users\Player\destination.sav", "b" * 64),
    )
    result = build_result(
        report,
        build_player_summary(report, SidecarInput(), False),
        False,
        "/Users/Player/continued.sav",
        "raw",
    )
    assert cast(dict[str, object], result["source"])["file"] == "saves/source.srm"
    assert cast(dict[str, object], result["destination"])["file"] == "destination.sav"
    assert cast(dict[str, object], result["output"])["file"] == "continued.sav"
    assert "Users" not in json.dumps(result)
    assert cast(dict[str, object], result["tool"])["version"] == version("saveconv")
    kept = cast(list[dict[str, object]], result["kept"])
    assert {e["kind"] for e in kept} == {"story_kept"}
    assert all(e["kind"] in PLAYER_KINDS for e in kept)
    refusal = refused_result("output already exists: /Users/Player/continued.sav")
    assert "Users" not in json.dumps(refusal)
    assert cast(dict[str, object], refusal["refusal"])["kind"] in PLAYER_KINDS


def test_grouped_history_loss_requires_every_record_to_be_restorable() -> None:
    fields = ("canonical.ds_history.minimap", "canonical.ds_history.bestiary")
    report = ConversionReport(
        status="ok",
        meta=PlanMeta("chrono-trigger", "ds-raw", "snes-raw", "chrono_trigger.snes.campaign", 0, 0),
        mapped_fields=(),
        losses=(
            PlanLoss(
                "canonical.ds_history", "lossy", "DS records stay behind.", capture_fields=fields
            ),
        ),
        sidecar_captures=(SidecarCapture(fields[0], 1, 0, "cannot carry"),),
    )
    summary = build_player_summary(report, SidecarInput(), False)
    incomplete = build_result(report, summary, False, "out.srm", "raw")
    assert cast(list[dict[str, object]], incomplete["losses"])[0]["restorable"] is False
    report = replace(
        report,
        sidecar_captures=(
            *report.sidecar_captures,
            SidecarCapture(fields[1], 1, 0, "cannot carry"),
        ),
    )
    complete = build_result(report, summary, False, "out.srm", "raw")
    assert cast(list[dict[str, object]], complete["losses"])[0]["restorable"] is True


def test_unknown_planner_notes_are_technical_only_and_preview_names_output() -> None:
    detail = "reverse SNES planning does not own map/world writes; CT-012"
    report = ConversionReport(
        status="ok",
        meta=PlanMeta("chrono-trigger", "ds-raw", "snes-raw", "chrono_trigger.snes.default", 0, 0),
        mapped_fields=(),
        warnings=(detail,),
        losses=(
            PlanLoss(
                "canonical.resources.gold",
                "lossy",
                "Gold was limited to the destination game's maximum.",
            ),
        ),
    )
    summary = build_player_summary(
        report, SidecarInput(candidates=("possible.restoration.json",)), True
    )
    result = build_result(report, summary, True, "continued.srm", "raw")
    assert result["warnings"] == [] and result["notes"] == []
    assert detail in str(result["technical"]) and detail not in str(result["text"])
    assert "Would write continued.srm" in str(result["text"])
    assert "Possible matches in this folder: possible.restoration.json" in str(result["text"])
    assert "first trip" not in str(result["text"])
    assert str(cast(dict[str, object], result["restorationFile"])["note"]) in str(result["text"])


def test_equipment_names_and_counts_aggregate_across_characters() -> None:
    report = ConversionReport(
        status="ok",
        meta=PlanMeta("chrono-trigger", "ds-raw", "snes-raw", "chrono_trigger.snes.campaign", 0, 0),
        mapped_fields=(),
        losses=tuple(
            PlanLoss(
                f"canonical.characters.{name}.equipment.helmet",
                "lossy",
                "Master's Crown (0x201B): cannot carry",
                0x201B,
            )
            for name in ("crono", "marle")
        ),
    )
    summary = build_player_summary(report, SidecarInput(), False)
    result = build_result(report, summary, False, "continued.srm", "raw")
    items = cast(
        list[dict[str, object]], cast(list[dict[str, object]], result["losses"])[0]["items"]
    )
    assert items == [{"id": 0x201B, "name": "Master's Crown", "count": 2}]
    assert str(result["text"]).count("Master's Crown") == 1
    assert "Master's Crown x2" in str(result["text"])


def test_bag_loss_text_uses_the_recorded_quantity() -> None:
    report = ConversionReport(
        status="ok",
        meta=PlanMeta("chrono-trigger", "ds-raw", "snes-raw", "chrono_trigger.snes.campaign", 0, 0),
        mapped_fields=(),
        losses=(
            PlanLoss(
                "canonical.inventory.ds_only[0x201B]",
                "lossy",
                "Master's Crown (0x201B): cannot carry",
                {"count": 3},
            ),
        ),
    )
    summary = build_player_summary(report, SidecarInput(), False)
    assert "Master's Crown x3" in str(summary["text"])

"""The CLI's player-facing loss and destination lines."""

from types import SimpleNamespace
from typing import cast

import pytest

from saveconv import cli_player, player_summary
from saveconv.cli_sidecar import SidecarInput
from saveconv.core.plans.conversion_plan import PlanAssumption
from saveconv.core.plans.report import ConversionReport
from saveconv.games.chrono_trigger.planners import ds_completion
from saveconv.player_refusals import classify_refusal
from saveconv.player_result import (
    _warning_subject,  # pyright: ignore[reportPrivateUsage]
    refused_result,
)


def _report(
    losses: list[tuple[str, str]],
    target_format: str,
    profile: str,
    assumptions: tuple[PlanAssumption, ...] = (),
) -> ConversionReport:
    return cast(
        ConversionReport,
        SimpleNamespace(
            losses=[SimpleNamespace(field=field, reason=reason) for field, reason in losses],
            meta=SimpleNamespace(target_format=target_format, target_profile=profile),
            assumptions=assumptions,
        ),
    )


def test_item_losses_are_one_line_with_names_and_history_reads_as_written() -> None:
    items = [
        (f"canonical.inventory.ds_only[0x40{index:02X}]", f"Item {index} (0x40{index:02X}): x")
        for index in range(14)
    ]
    report = _report(
        [
            *items,
            ("canonical.ds_history.records", "DS records: bestiary unavailable on SNES"),
            ("canonical.resources.save_count", "DS save count stops at 99"),
            ("canonical.names.characters.crono", "kept"),
            ("canonical.names.characters.marle", "kept"),
        ],
        "snes-raw",
        "chrono_trigger.snes.campaign",
    )

    lines = player_summary.loss_lines(report)  # pyright: ignore[reportPrivateUsage]

    assert len(lines) == 4
    assert lines[0].endswith("Items: " + ", ".join(f"Item {n}" for n in range(12)) + " and 2 more.")
    assert lines[1] == "Loss: DS records stay on DS; the restoration file brings them back."
    assert lines[2] == "Loss: The save count was limited to the destination game's maximum."
    assert lines[3] == "Loss: Names that cannot be represented were kept from the destination."


def test_destination_line_names_ds_content_only_when_it_is_inherited() -> None:
    kept = player_summary.kept_line  # pyright: ignore[reportPrivateUsage]
    forward = _report([], "ds-raw", "chrono_trigger.ds.campaign")

    assert "DS-only content" in kept(forward, False)
    assert "DS-only content" not in kept(forward, True)
    assert "DS-only content" not in kept(_report([], "snes-raw", "x.campaign"), False)
    assert "story, location" in kept(_report([], "snes-raw", "chrono_trigger.snes.default"), False)


def test_new_game_plus_source_names_the_extras_it_moved_and_those_it_could_not() -> None:
    completion = PlanAssumption(
        ds_completion.FIELD, "derived", f"{ds_completion.REASON_PREFIX} x", chosen_value=3
    )
    report = _report([], "ds-raw", "chrono_trigger.ds.campaign", (completion,))

    kept = player_summary.kept_line(report, False)  # pyright: ignore[reportPrivateUsage]
    summary = player_summary.summarize(
        {"outcome_summary": {"transferred": ["characters", "ds_history"]},
         "meta": {"target_profile": "x.campaign"},
         "sidecar": {"input": None}, "losses": [], "warnings": [],
         "preserved_target_features": [{
             "field": "canonical.ds_history",
             "reason": "The output inherits from the destination save: DS records: Extras unlocks",
         }],
         "assumptions": [completion.to_dict()]},
        False,
    )
    (note,) = cast(list[dict[str, str]], summary["notes"])
    inherited = [e["what"] for e in cast(list[dict[str, str]], summary["kept"])]

    # The destination's records are an addition to the finished game's, and the row says so.
    assert any(w.startswith("Beyond the finished game's Extras, the output") for w in inherited)

    # The derived DS-only writes are described by the note, not listed as moved.
    assert "ds_history" not in cast(list[str], summary["transferred"])

    assert "Extras beyond the finished game's" in kept
    assert note["kind"] == "ds_records"
    assert "clear count 3" in note["text"] and "Ending Log" in note["text"]


def test_refusal_inside_a_ds_only_area_is_only_the_player_instruction() -> None:
    message = (
        "cannot apply conversion plan with error-level issues: canonical.progress.story_state: "
        "This save was made inside a DS-only area (Arena of the Ages, Lost Sanctum or "
        "Dimensional Vortex). Leave the area, save on the world map or at another save point, "
        "and convert that save. (to keep the destination's story and move player state only, "
        "use --keep-destination-story)"
    )

    explained = cli_player.explain_failure(message)

    assert explained.startswith("This save was made inside a DS-only area")
    assert explained.endswith("and convert that save.")
    assert (
        cli_player.explain_failure(
            "cannot apply conversion plan with error-level issues: canonical.x.y: plain cause"
        )
        == "plain cause"
    )


def test_deliberately_kept_techniques_and_keys_are_not_cli_losses() -> None:
    report = _report(
        [
            ("canonical.techs.counts", "Tech state retained because magic access differs"),
            (
                "canonical.inventory.key_item[0x5001]",
                "key items follow preserved DS template story state",
            ),
            ("canonical.party.active", "party membership retained"),
            (
                "canonical.inventory.key_item[0x5002]",
                "key items follow preserved SNES template story state",
            ),
        ],
        "ds-raw",
        "chrono_trigger.ds.default",
    )
    lines = player_summary.loss_lines(report)  # pyright: ignore[reportPrivateUsage]
    assert lines == []


@pytest.mark.parametrize(
    ("detail", "kind"),
    [
        ("selected SNES source slot 1 is empty/unused", "empty_slot"),
        ("checksum mismatch", "invalid_slot"),
        ("The item bag in this save is damaged: 9 entries", "damaged_bag"),
        ("save point required", "save_point"),
        ("unsupported story counter", "story_position"),
        ("invalid marker", "save_record"),
        ("malformed wrapper", "wrapper"),
        ("Choose different platforms", "same_platform"),
        ("output already exists", "output_exists"),
        ("Steam gate refused", "steam_gate"),
        ("inconsistent tech data", "techniques"),
        ("source names cannot be read", "version"),
    ],
)
def test_refusal_protocol_keeps_action_and_diagnostics(detail: str, kind: str) -> None:
    result = refused_result(detail)
    assert result["status"] == "refused"
    assert result["refusal"] == classify_refusal(detail)
    assert classify_refusal(detail)["kind"] == kind
    assert classify_refusal(detail)["nextStep"]
    assert result["technical"] == {"detail": detail}


def test_a_technique_warning_is_about_the_source_save() -> None:
    # The page places a warning beside the file it concerns; other warnings name no file.
    report = cast(ConversionReport, SimpleNamespace())
    assert _warning_subject("Frog: technique data is unusual in this save.", report) == "source"
    assert _warning_subject("Names use the destination game's text style.", report) is None


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        (["restored", "restored"], "2 values restored."),
        (["restored", "new-cycle", "new-cycle"],
         "1 value restored. 2 values were left out because this save started New Game+"),
        (["new-cycle"], "no values needed restoring. 1 value was left out because"),
    ],
    ids=["same-cycle", "new-cycle", "only-dropped"],
)
def test_restoration_note_counts_values_a_new_cycle_left_out(
    statuses: list[str], expected: str
) -> None:
    rows = [
        SimpleNamespace(status="not_written", reason="captured in another New Game+ cycle; x")
        if status == "new-cycle" else SimpleNamespace(status=status, reason="restored")
        for status in statuses
    ]
    report = cast(ConversionReport, SimpleNamespace(sidecar_restorations=rows))
    used = SidecarInput(report={"path": "a/old.restoration.json", "origin": "explicit",
                                "status": "applied", "reason": None})

    assert expected in player_summary.restoration_message(report, used, True)

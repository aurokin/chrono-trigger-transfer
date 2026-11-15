"""The CLI's player-facing loss and destination lines."""

from types import SimpleNamespace
from typing import cast

from saveconv import cli_player
from saveconv.core.plans.report import ConversionReport


def _report(losses: list[tuple[str, str]], target_format: str, profile: str) -> ConversionReport:
    return cast(
        ConversionReport,
        SimpleNamespace(
            losses=[SimpleNamespace(field=field, reason=reason) for field, reason in losses],
            meta=SimpleNamespace(target_format=target_format, target_profile=profile),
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

    lines = cli_player._loss_lines(report)  # pyright: ignore[reportPrivateUsage]

    assert len(lines) == 4
    assert lines[0].endswith("Items: " + ", ".join(f"Item {n}" for n in range(12)) + " and 2 more.")
    assert lines[1] == "Loss: DS records: bestiary unavailable on SNES."
    assert lines[2].endswith("(DS save count stops at 99)")
    assert lines[3].endswith("(2 values; details are in the report)")


def test_destination_line_names_ds_content_only_when_it_is_inherited() -> None:
    kept = cli_player._kept_line  # pyright: ignore[reportPrivateUsage]
    forward = _report([], "ds-raw", "chrono_trigger.ds.campaign")

    assert "DS-only content" in kept(forward, False)
    assert "DS-only content" not in kept(forward, True)
    assert "DS-only content" not in kept(_report([], "snes-raw", "x.campaign"), False)
    assert "story, location" in kept(_report([], "snes-raw", "chrono_trigger.snes.default"), False)

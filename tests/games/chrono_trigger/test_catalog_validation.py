from __future__ import annotations

# pyright: reportPrivateUsage=false
from pathlib import Path
from typing import Any, cast

import pytest

import saveconv.games.chrono_trigger.catalog_validation as cv
from saveconv.games.chrono_trigger.adapters.ds import (
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MAP_ID_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_OFFSET,
    POSITION_WORD_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    TIMER_MIRROR_OFFSET,
    TIMER_OFFSET,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.template_compatibility import TemplateCandidate


def _encode_ds_text(text: str) -> bytes:
    payload = text.encode("shift_jis")
    if len(payload) > NAME_TEXT_LENGTH:
        raise AssertionError("test fixture text exceeds DS text length")
    return payload + b"\x00" * (NAME_TEXT_LENGTH - len(payload))


def _make_ds_slot(
    *,
    party: bytes = b"\x00\x01\x02",
    map_id: int = 464,
    position: tuple[int, int] = (24, 22),
) -> bytes:
    slot = bytearray(SLOT_SIZE)
    slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH] = _encode_ds_text("Epoch")
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = party
    slot[MONEY_OFFSET : MONEY_OFFSET + 4] = (123).to_bytes(4, "little")
    slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = (4).to_bytes(4, "little")
    slot[TIMER_OFFSET : TIMER_OFFSET + 4] = (3600).to_bytes(4, "little")
    slot[TIMER_MIRROR_OFFSET : TIMER_MIRROR_OFFSET + 4] = (3600).to_bytes(4, "little")
    slot[MAP_ID_OFFSET : MAP_ID_OFFSET + 2] = map_id.to_bytes(2, "little")
    slot[POSITION_WORD_OFFSET : POSITION_WORD_OFFSET + 2] = (
        (position[0] | (position[1] << 8)).to_bytes(2, "little")
    )
    for index, name in enumerate(("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")):
        start = NAME_OFFSET + index * NAME_STRIDE
        slot[start : start + NAME_TEXT_LENGTH] = _encode_ds_text(name)
    return bytes(slot)


def _write_ds_raw_fixture(path: Path, *, checksum_valid: bool = True) -> None:
    raw = bytearray(MIN_FILE_SIZE)
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot_index in range(3):
        start = SLOT_BASE + slot_index * SLOT_SIZE
        raw[start : start + SLOT_SIZE] = _make_ds_slot()
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    if not checksum_valid:
        mutated = bytearray(out)
        mutated[SLOT_BASE + MONEY_OFFSET] ^= 0xFF
        out = bytes(mutated)
    path.write_bytes(out)


def _candidate(path: str, **overrides: object) -> TemplateCandidate:
    payload: dict[str, object] = {
        "template_id": "template_slot1",
        "fixture_id": "fixture",
        "family_id": "family",
        "spawn_profile_id": "late_open_hub_anchor",
        "path": path,
        "slot_number": 1,
        "band_id": "late_open_hub",
        "active_party": ("Crono", "Marle", "Lucca"),
        "support_level": "trusted",
        "selection_role": "primary",
        "map_id": 464,
        "position": {"x": 24, "y": 22},
        "notes": (),
    }
    payload.update(overrides)
    return TemplateCandidate(
        template_id=cast(str, payload["template_id"]),
        fixture_id=cast(str, payload["fixture_id"]),
        family_id=cast(str, payload["family_id"]),
        spawn_profile_id=cast(str, payload["spawn_profile_id"]),
        path=cast(str, payload["path"]),
        slot_number=cast(int, payload["slot_number"]),
        band_id=cast(Any, payload["band_id"]),
        active_party=cast(tuple[str, ...], payload["active_party"]),
        support_level=cast(Any, payload["support_level"]),
        selection_role=cast(Any, payload["selection_role"]),
        map_id=cast(int, payload["map_id"]),
        position=cast(dict[str, int], payload["position"]),
        notes=cast(tuple[str, ...], payload["notes"]),
    )


def test_validate_ds_template_catalog_accepts_matching_template(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    template_path = tmp_path / "template.sav"
    _write_ds_raw_fixture(template_path)
    monkeypatch.setattr(
        cv,
        "catalog_template_candidates",
        lambda *, include_supporting_only=True: (_candidate("template.sav"),),
    )

    report = cv.validate_ds_template_catalog(root=tmp_path)

    assert report.status == "ok"
    assert report.totals == {"templates": 1, "ok": 1, "errors": 0, "missing": 0}
    payload = report.to_dict()
    item = cast(list[dict[str, object]], payload["templates"])[0]
    assert item["status"] == "ok"
    assert item["actual"] == {
        "active_party": ["Crono", "Marle", "Lucca"],
        "map_id": 464,
        "position": {"x": 24, "y": 22},
        "band": {
            "band_id": "late_open_hub",
            "confidence": "strong",
            "map_id": 464,
            "position": {"x": 24, "y": 22},
        },
    }


def test_validate_ds_template_catalog_reports_metadata_mismatches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    template_path = tmp_path / "template.sav"
    _write_ds_raw_fixture(template_path)
    bad_candidate = _candidate(
        "template.sav",
        band_id="early_present",
        active_party=("Crono",),
        map_id=496,
        position={"x": 53, "y": 29},
    )
    monkeypatch.setattr(
        cv,
        "catalog_template_candidates",
        lambda *, include_supporting_only=True: (bad_candidate,),
    )

    report = cv.validate_ds_template_catalog(root=tmp_path)
    item = report.templates[0]

    assert report.status == "error"
    assert item.checks["file_exists"] is True
    assert item.checks["slot_index_valid"] is True
    assert item.checks["checksum_valid"] is True
    assert item.checks["active_party_matches_catalog"] is False
    assert item.checks["map_id_matches_catalog"] is False
    assert item.checks["position_matches_catalog"] is False
    assert item.checks["band_matches_catalog"] is False
    assert len(item.issues) == 4


def test_validate_ds_template_catalog_reports_missing_template(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        cv,
        "catalog_template_candidates",
        lambda *, include_supporting_only=True: (_candidate("missing.sav"),),
    )

    report = cv.validate_ds_template_catalog(root=tmp_path)

    assert report.totals == {"templates": 1, "ok": 0, "errors": 1, "missing": 1}
    assert report.templates[0].checks["file_exists"] is False
    assert report.templates[0].issues == ("catalog template file is missing",)


def test_validate_ds_template_catalog_reports_parse_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    template_path = tmp_path / "template.sav"
    template_path.write_bytes(b"bad")
    monkeypatch.setattr(
        cv,
        "catalog_template_candidates",
        lambda *, include_supporting_only=True: (_candidate(str(template_path)),),
    )

    report = cv.validate_ds_template_catalog(root=tmp_path)

    assert report.status == "error"
    assert report.templates[0].checks["file_exists"] is True
    assert "invalid DS save size" in report.templates[0].issues[0]


def test_validate_ds_template_catalog_reports_invalid_slot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    template_path = tmp_path / "template.sav"
    _write_ds_raw_fixture(template_path)
    monkeypatch.setattr(
        cv,
        "catalog_template_candidates",
        lambda *, include_supporting_only=True: (
            _candidate("template.sav", slot_number=4),
        ),
    )

    report = cv.validate_ds_template_catalog(root=tmp_path)

    assert report.templates[0].checks["slot_index_valid"] is False
    assert "outside the DS slot range" in report.templates[0].issues[0]


def test_validate_ds_template_catalog_reports_invalid_checksum(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    template_path = tmp_path / "template.sav"
    _write_ds_raw_fixture(template_path, checksum_valid=False)
    monkeypatch.setattr(
        cv,
        "catalog_template_candidates",
        lambda *, include_supporting_only=True: (_candidate("template.sav"),),
    )

    report = cv.validate_ds_template_catalog(root=tmp_path)

    assert report.templates[0].checks["checksum_valid"] is False
    assert report.templates[0].actual["map_id"] is None
    assert report.templates[0].actual["position"] is None
    assert "catalog slot checksum is invalid" in report.templates[0].issues


def test_validate_ds_template_catalog_passes_supporting_filter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed: list[bool] = []

    def _mock_candidates(*, include_supporting_only: bool = True) -> tuple[TemplateCandidate, ...]:
        observed.append(include_supporting_only)
        return ()

    monkeypatch.setattr(cv, "catalog_template_candidates", _mock_candidates)

    report = cv.validate_ds_template_catalog(root=tmp_path, include_supporting_only=False)

    assert observed == [False]
    assert report.totals == {"templates": 0, "ok": 0, "errors": 0, "missing": 0}


def test_private_catalog_validation_helpers_cover_defensive_shapes() -> None:
    assert cv._extract_actual_party(None) == ()
    assert cv._extract_actual_party({"active": "bad"}) == ()
    assert cv._position_payload(None) is None

from __future__ import annotations

import json
from pathlib import Path

from saveconv.games.chrono_trigger.ir import CharacterCanonical, ChronoTriggerIr


def test_character_canonical_to_dict_omits_unknown_fields() -> None:
    assert CharacterCanonical().to_dict() == {}


def test_character_canonical_to_dict_includes_known_fields() -> None:
    character = CharacterCanonical(
        level=12,
        exp=34567,
        next_level_exp=123,
        current_hp=222,
        max_hp=250,
        base_max_hp=200,
        current_mp=18,
        max_mp=24,
        stats={"power": 16},
        equipment={"weapon": 7},
    )

    assert character.to_dict() == {
        "level": 12,
        "exp": 34567,
        "next_level_exp": 123,
        "current_hp": 222,
        "max_hp": 250,
        "base_max_hp": 200,
        "current_mp": 18,
        "max_mp": 24,
        "stats": {"power": 16},
        "equipment": {"weapon": 7},
    }


def test_ir_allows_adapter_specific_native_format_details() -> None:
    ir = ChronoTriggerIr(
        meta={
            "game": "chrono-trigger",
            "source": {"format": "ds-raw", "slot": 0, "region": None},
            "parser_version": "v1",
            "checksum_valid": True,
            "warnings": [],
        },
        canonical={
            "names": {
                "characters": {
                    "Crono": None,
                    "Marle": None,
                    "Lucca": None,
                    "Robo": None,
                    "Frog": None,
                    "Ayla": None,
                    "Magus": None,
                },
                "epoch": None,
            },
            "resources": {
                "gold": None,
                "save_count": None,
                "silver_points": None,
                "cat_food": None,
            },
            "party": {"active": []},
            "characters": {
                "Crono": {},
                "Marle": {},
                "Lucca": {},
                "Robo": {},
                "Frog": {},
                "Ayla": {},
                "Magus": {},
            },
            "inventory": {
                "native_items": [],
                "canonical_items": [],
                "mapping_ready": False,
            },
            "progress": {
                "timer": None,
                "world": None,
                "position": None,
                "story_state": None,
            },
        },
        native={
            "source": {
                "format_specific": {
                    "header_marker": "CTDS",
                    "slot_base": 0x28,
                    "slot_stride": 0x2800,
                },
                "offsets": {"money": [0x0D44, 0x0D45, 0x0D46, 0x0D47]},
                "raw_checksum": {"slot": 0x1234},
            },
            "target_templates": {},
        },
        confidence={"canonical.resources.gold": "confirmed"},
        opaque={"notes": [], "unknown_regions": []},
    )

    assert ir.to_dict()["native"]["source"]["format_specific"] == {
        "header_marker": "CTDS",
        "slot_base": 0x28,
        "slot_stride": 0x2800,
    }


def test_ir_schema_requires_confidence_section() -> None:
    schema = json.loads(Path("schemas/chrono-trigger-ir.schema.json").read_text(encoding="utf-8"))

    assert "confidence" in schema["required"]

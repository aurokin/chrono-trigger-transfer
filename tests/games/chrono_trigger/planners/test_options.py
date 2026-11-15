"""Native option vectors and masked preference ownership."""

from dataclasses import replace

import pytest
from story_saves import ordinary_plan, other, patch, save

from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_CAMPAIGN,
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_SNES_CAMPAIGN,
    CHRONO_TRIGGER_SNES_DEFAULT,
    CapabilityProfile,
)
from saveconv.games.chrono_trigger.planners.options import apply_options


@pytest.mark.parametrize("profile", [
    CHRONO_TRIGGER_DS_DEFAULT, CHRONO_TRIGGER_DS_CAMPAIGN,
    CHRONO_TRIGGER_SNES_DEFAULT, CHRONO_TRIGGER_SNES_CAMPAIGN,
], ids=["ds-default", "ds-campaign", "snes-default", "snes-campaign"])
def test_native_preference_translation(profile: CapabilityProfile):
    fmt = "ds-raw" if profile.target_format == "ds-raw" else "snes-raw"
    source = save(other(fmt), 0)
    target = save(fmt, 2)
    # Owner native vectors: Active, 5/5, menu-memory off. SNES remembers
    # techniques; the DS actions selector has the matching active-low flags.
    source_offset, target_offset = (0x590, 0xD7E) if fmt == "ds-raw" else (0xD7E, 0x590)
    source_bytes = [0xC4, 0xA0, 1] if fmt == "ds-raw" else [0x24, 0xA0, 0x25]
    source = patch(source, dict(enumerate(source_bytes, source_offset)))
    target = patch(target, dict(enumerate([0x98, 0x47, 0xFC], target_offset)))
    plan = ordinary_plan(source, target, profile)
    writes = [w for w in plan.writes if w.planner == "options"]
    expected = [0xBC, 0x60, 0xFE] if fmt == "ds-raw" else [0xDC, 0x60]
    assert [w.value_preview for w in writes] == expected
    assert [w.offset for w in writes] == list(range(target_offset, target_offset + len(expected)))
    assert plan.assumptions[-1].field == "canonical.options"
    preserved = [p for p in plan.preserved_target_features
                 if p.field.startswith("canonical.options")]
    assert len(preserved) == 4


@pytest.mark.parametrize("raw", [None, [0] * 11, [0] * 11 + [256], [0] * 11 + ["unknown"]],
                         ids=["absent", "short", "out-of-range", "unknown"])
def test_unconfirmed_option_bytes_are_not_written(raw: object):
    source, target = save("snes-raw", 0), save("ds-raw", 2)
    baseline = ordinary_plan(source, target, CHRONO_TRIGGER_DS_DEFAULT)
    source.ir.native["source"]["format_specific"]["options_bytes"] = raw
    result = apply_options(replace(baseline, writes=()), source=source.ir, target=target.ir,
                           profile=CHRONO_TRIGGER_DS_DEFAULT)
    assert not result.writes


def test_disabled_profile_and_missing_target_do_not_own_options():
    source, target = save("snes-raw", 0), save("ds-raw", 2)
    profile = replace(CHRONO_TRIGGER_DS_DEFAULT, write_enabled_field_groups=frozenset())
    plan = ordinary_plan(source, target, CHRONO_TRIGGER_DS_DEFAULT)
    assert apply_options(plan, source=source.ir, target=target.ir, profile=profile) is plan
    assert apply_options(plan, source=source.ir, target=None,
                         profile=CHRONO_TRIGGER_DS_DEFAULT) is plan


@pytest.mark.parametrize("speed,message,mode,memory", [
    (0, 7, 0, 0), (7, 0, 1, 1), (3, 6, 1, 0), (6, 2, 0, 1),
], ids=["fast-wait", "slow-active", "mixed-active", "mixed-wait"])
def test_owned_preferences_return_and_unowned_flags_stay(
    speed: int, message: int, mode: int, memory: int,
):
    source = patch(save("snes-raw", 0), {
        0x590: speed | (mode << 6) | (memory << 5),
        0x591: (message << 3) | 5 | (memory << 6) | (mode << 7),
    })
    ds_target = save("ds-raw", 2)
    forward = ordinary_plan(source, ds_target, CHRONO_TRIGGER_DS_DEFAULT)
    ds_result = patch(ds_target, {
        w.offset: w.value_preview for w in forward.writes
        if w.planner == "options" and isinstance(w.value_preview, int)
    })
    selector = ds_result.slot[0xD80] & 3
    assert selector == ((~ds_result.slot[0xD7F] >> 6) & 3)
    snes_target = patch(save("snes-raw", 2), {0x590: 0x98, 0x592: 0xA5})
    reverse = ordinary_plan(ds_result, snes_target, CHRONO_TRIGGER_SNES_DEFAULT)
    snes_result = patch(snes_target, {
        w.offset: w.value_preview for w in reverse.writes
        if w.planner == "options" and isinstance(w.value_preview, int)
    })
    assert snes_result.slot[0x590] & 0x67 == source.slot[0x590] & 0x67
    assert snes_result.slot[0x591] == source.slot[0x591]
    assert snes_result.slot[0x590] & 0x98 == 0x98
    assert snes_result.slot[0x592] == 0xA5

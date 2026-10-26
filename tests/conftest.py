"""Suite-wide collection rules and property-test budgets."""

import sys

import pytest
from hypothesis import HealthCheck, settings

# The RetroArch runtime harness is a POSIX developer tool: it locks sessions with fcntl,
# keeps the host awake with macOS caffeinate and links content with symlinks. The
# converter and its CLI do not import it, so Windows runs skip only these modules.
collect_ignore = (
    [
        "core/test_retroarch_session.py",
        "games/chrono_trigger/test_navigation_live.py",
        "games/chrono_trigger/test_navigation_world_live.py",
        "games/chrono_trigger/test_runtime_cli.py",
        "games/chrono_trigger/test_runtime_harness.py",
    ]
    if sys.platform == "win32"
    else []
)

# The default profile keeps fuzz tests fast and reproducible: a fixed example budget,
# derandomized generation and no example database written into the checkout. Run
# `pytest --hypothesis-profile=deep tests/test_corrupted_inputs.py` for a longer random search.
settings.register_profile(
    "ci",
    max_examples=30,
    deadline=None,
    derandomize=True,
    database=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
settings.register_profile("deep", settings.get_profile("ci"), max_examples=2000, derandomize=False)
settings.load_profile("ci")


# pytest exports each test ID in PYTEST_CURRENT_TEST, and Windows caps environment
# variables at 32,767 characters, so a long bytes parameter fails only there. Refuse
# such IDs on every platform; give the parametrize explicit ids= instead.
_MAX_TEST_ID = 4096


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    long_ids = [item.nodeid[:100] for item in items if len(item.nodeid) > _MAX_TEST_ID]
    if long_ids:
        raise pytest.UsageError(f"Test IDs too long for Windows; add ids=: {long_ids}")

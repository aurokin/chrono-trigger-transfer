#!/usr/bin/env bash
# T0: the checks that run before every commit (AGENTS.md, plans/process.md).
# Exits non-zero at the first failure; never pipe this into tail or head.
set -euo pipefail
cd "$(dirname "$0")/.."

uv run ruff check src tests docs
uv run basedpyright
uv run xenon --max-absolute C --max-modules B --max-average A src tests

# Windows omits the POSIX runtime harness tests, as in CI.
case "$(uname -s)" in
    MINGW*|MSYS*) set -- --cov-fail-under=0 ;;
    *) set -- ;;
esac
uv run pytest -q "$@"
SAVECONV_LOCAL_DATA=/nonexistent uv run pytest -q "$@"
echo "T0 passed"

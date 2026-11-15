.PHONY: test test-fast

PYTEST ?= uv run pytest -q
PYTEST_ARGS ?=

test:
	$(PYTEST) $(PYTEST_ARGS)

test-fast:
	$(PYTEST) --no-cov $(PYTEST_ARGS)

.PHONY: check
check:
	scripts/check.sh

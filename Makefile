.PHONY: check lint no-print format-check typecheck arch test test-integration test-model

check: lint no-print format-check typecheck arch test

lint:
	uv run ruff check .

no-print:
	uv run ruff check --select T20 src

format-check:
	uv run ruff format --check .

typecheck:
	uv run mypy

# Layer contracts from pyproject.toml [tool.importlinter] (acceptance 42, 43).
# --no-cache: no .import_linter_cache folder is written into the repo.
arch:
	uv run lint-imports --no-cache

test:
	uv run pytest -m "not integration and not model" --cov=src/exegesis --cov-fail-under=99

# Needs EXEGESIS_TEST_DATABASE_URL (locally: uv run --env-file .env make test-integration).
# --tb=short and no --showlocals, so local values such as URLs are never printed.
# Coverage is reported (with missing lines) but is not a gate: no --cov-fail-under.
test-integration:
	uv run pytest -m integration --tb=short --cov=src/exegesis --cov-report=term-missing

# Real bge-m3 (ADR-0002): needs the embedding group and the local model files, and
# about 2.5 GiB of memory at peak. Not part of make check or CI. --tb=short, no locals.
test-model:
	uv run pytest -m model --tb=short

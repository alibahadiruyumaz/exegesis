.PHONY: check lint no-print format-check typecheck test

check: lint no-print format-check typecheck test

lint:
	uv run ruff check .

no-print:
	uv run ruff check --select T20 src

format-check:
	uv run ruff format --check .

typecheck:
	uv run mypy

test:
	uv run pytest --cov=src/exegesis --cov-fail-under=70

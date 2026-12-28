# Contributing

Read [AGENTS.md](AGENTS.md) for the full working rules and [spec.md](spec.md) for the scope. Both are in Turkish.

## Plan first

Before you write code, share a plan and wait for the maintainer to approve it. Keep changes inside the scope of `spec.md`; propose anything outside it instead of building it. Ask before you add a dependency.

## Setup

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/), GNU Make and Docker with Compose.

```
uv sync --locked
```

That is enough for `make check`. To run the embedding model, add its group:

```
uv sync --locked --group embedding
```

If you have installed that group, keep the flag on later syncs. A plain `uv sync` removes its packages.

## Checks

```
make check
```

The command runs lint, the `print` ban, the format check, mypy, the import contracts and the tests with a 90% coverage gate. It stops at the first failure and needs no database, model or API key. Run it before each commit. Fix the cause of a failure; do not delete tests, weaken assertions or swallow exceptions.

## Integration tests

You need PostgreSQL for these. Copy the example environment file:

```
cp .env.example .env
```

In `.env`, set `POSTGRES_PASSWORD` (letters and digits, so the URL needs no escaping) and:

```
EXEGESIS_TEST_DATABASE_URL=postgresql://exegesis:YOUR_PASSWORD@127.0.0.1:5432/exegesis_test
```

Then start the database and run the tests:

```
docker compose up -d --wait db
```

```
uv run --env-file .env make test-integration
```

**The tests empty the tables of the test database.** They refuse to run if its name does not end in `_test` or if it matches `EXEGESIS_DATABASE_URL`. Compose creates `exegesis_test` only when it first creates the data volume.

Never commit `.env` or paste its values into an issue, a log or a prompt.

## Real API calls cost money

`make check` and `make test-integration` call no model provider. These do:

- a question sent to `POST /ask` or the web UI, including the `api` service that `docker compose up` starts
- `exegesis eval --answers` (Claude)
- `exegesis judge` (Gemini)

Get the maintainer's approval before an eval or judge run. Do not run anything with `--split test` or `--confirm-test`: only the maintainer measures the test set.

## Commits

Use [Conventional Commits](https://www.conventionalcommits.org/) with an English subject, such as `fix: reject an empty question`. Pick the type from `feat`, `fix`, `test`, `docs`, `chore` and `revert`. Give each commit one purpose. If an AI model wrote the change, add a blank line and a `Co-Authored-By` line naming it.

Code, identifiers and commit messages are in English.

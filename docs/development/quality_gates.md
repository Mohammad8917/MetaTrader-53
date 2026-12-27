# Infrastructure quality gates

This document defines the executable local equivalents of the required CI gates. The workflow is authoritative for the supported Windows/Python matrix; a local pass does not replace a CI run.

## Reproducible environment

- `uv.lock` is committed and is the sole dependency-resolution record.
- `uv lock --check` rejects missing or stale lock content.
- `uv sync --locked --group dev` installs exactly the committed dependency graph and never resolves new versions.
- Runtime dependencies remain empty until an approved product requirement owns each dependency.
- CI is read-only. It never writes to the repository or generates a replacement lock. Dependency updates must be deliberate changes reviewed and committed through the normal workflow.

## Quality commands

- `uv run --locked ruff format --check .`
- `uv run --locked ruff check .`
- `uv run --locked mypy src/metatrader` (strict mode is configured centrally in `pyproject.toml`)
- `uv run --locked lint-imports`
- `uv run --locked pytest`
- `uv run --locked bandit -r src/metatrader -c pyproject.toml`
- `uv run --locked pip-audit`
- `uv build --no-build-isolation`

## Compatibility gate

CI runs on Windows for CPython 3.13, 3.14, and 3.15. The 3.15 entry resolves the current stable patch release. The matrix must be extended when a new stable feature series becomes supported; prereleases are not treated as stable support. Every matrix leg explicitly passes its interpreter to uv so `.python-version` cannot silently override the CI matrix.

## Coverage gate

Branch coverage and a 100% threshold are configured. The current scaffold contains no product implementation, so coverage is not yet a meaningful acceptance result and is not run against empty package placeholders. Once executable product code is introduced, CI must run branch coverage with `--cov=metatrader --cov-branch --cov-fail-under=100`; no reduction of the threshold is permitted without a formally approved policy change.

## Evidence status

Configuration presence is not a pass. Compatibility and security remain unproven until the exact commit has successful CI runs on every required matrix leg and the resulting run URLs are recorded in the evidence register.
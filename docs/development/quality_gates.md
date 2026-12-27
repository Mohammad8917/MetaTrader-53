# Infrastructure quality gates

This document defines the executable local equivalents of the required CI gates. The workflow is authoritative for the supported Windows/Python matrix; a local pass does not replace a CI run.

## Reproducible environment

- `uv.lock` is committed and is the sole dependency-resolution record.
- `uv lock --check` rejects missing or stale lock content.
- `uv sync --locked --extra desktop --group dev` installs exactly the committed dependency graph and never resolves new versions.
- The base install remains free of runtime dependencies; the optional `desktop` extra owns the local Windows interaction and chart-image toolchain.
- CI is read-only. It never writes to the repository or generates a replacement lock. Dependency updates must be deliberate changes reviewed and committed through the normal workflow.

## Desktop interaction toolchain

- `pywinauto` owns Windows window/control discovery and all mouse/keyboard input.
- `mss` owns local screen capture of the active chart region.
- `opencv-python-headless` owns local image preprocessing and geometric/visual checks.
- Do not add PyAutoGUI as a second mouse/keyboard owner or add remote market-data clients.
- All pinned versions must install and import on Windows CPython 3.13, 3.14, and 3.15.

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

Every pytest invocation now collects package-wide branch coverage through the mandatory pytest configuration: `--cov=metatrader --cov-branch --cov-report=term-missing`. The configured `fail_under = 100` threshold is therefore enforced in every Windows/Python CI matrix leg; a plain passing test count is insufficient if any statement or branch is uncovered. No reduction of the threshold is permitted without a formally approved policy change.

A 100% result applies only to the executable code present at the exact tested commit. It does not prove unimplemented product capabilities, live-terminal behavior, OCR accuracy, chart calibration, or trading-analysis quality. Those require their own integration and acceptance evidence.

## Evidence status

Configuration presence is not a pass. Compatibility and security remain unproven until the exact commit has successful CI runs on every required matrix leg and the resulting run URLs are recorded in the evidence register.

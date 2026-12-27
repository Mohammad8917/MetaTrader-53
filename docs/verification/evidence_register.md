# Evidence register

Record each verification item with a stable identifier, requirement reference, exact commit SHA, environment, command or procedure, result, artifact location, reviewer, and date. Statuses distinguish not assessed, passed, failed, blocked, and not applicable. Missing evidence is not a pass.

## Infrastructure bootstrap

The infrastructure configuration has been added, but it is not yet accepted as verified. CI can generate a missing uv lock on a main-branch push and commit only that generated file. The lock must then be verified again on the resulting commit.

Required evidence still pending:
- Windows / CPython 3.13 test, lint, formatting, strict typing, and architecture-boundary checks.
- Windows / CPython 3.14 test, lint, formatting, strict typing, and architecture-boundary checks.
- Windows / CPython 3.15 test, lint, formatting, strict typing, and architecture-boundary checks.
- Dependency vulnerability audit, Bandit scan, and build validation on the final lock-bearing commit.
- A successful post-lock CI run proving `uv lock --check` and `uv sync --locked`.

Do not mark any of these items passed based solely on workflow or configuration presence.
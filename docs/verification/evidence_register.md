# Evidence register

Record each verification item with a stable identifier, requirement reference, exact commit SHA, environment, command or procedure, result, artifact location, reviewer, and date. Statuses distinguish not assessed, passed, failed, blocked, and not applicable. Missing evidence is not a pass.

## Infrastructure bootstrap

The infrastructure configuration has been added, but it is not yet accepted as verified. The first successful CI run must generate the uv lock artifact if no committed lock exists. Review and commit that generated lock, then require a second CI run against the committed lock.

Required evidence still pending:
- Windows / CPython 3.13 test, lint, formatting, strict typing, and architecture-boundary checks.
- Windows / CPython 3.14 test, lint, formatting, strict typing, and architecture-boundary checks.
- Windows / CPython 3.15 test, lint, formatting, strict typing, and architecture-boundary checks.
- Dependency vulnerability audit, Bandit scan, and build validation.
- A successful post-lock CI run proving `uv lock --check` and `uv sync --locked`.

Do not mark any of these items passed based solely on workflow or configuration presence.
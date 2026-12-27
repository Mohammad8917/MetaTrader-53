# File and package manifest

This manifest inventories maintained paths and their canonical owners. Update it in the same change as any package/file addition, move, rename, or removal. Each maintained Python package must have one primary responsibility, explicit interfaces and consumers, dependency declarations, test boundary, and evidence location.

Do not duplicate the normative requirement register in MT5-HUMAN-FOUNDATION.

## Engineering infrastructure ownership

| Path | Sole responsibility |
|---|---|
| `pyproject.toml` | Canonical Python project metadata, dependency groups, build backend, and tool configuration |
| `.python-version` | Local default CPython interpreter version; CI matrix selection overrides it explicitly |
| `uv.lock` | Generated, hash-pinned dependency resolution; owned by uv and never edited manually |
| `.gitattributes` | Repository-wide text and line-ending normalization |
| `.github/workflows/ci.yml` | Required Windows/Python CI, quality gates, security checks, and build validation |
| `.github/workflows/codeql.yml` | Scheduled and change-triggered CodeQL analysis |
| `.github/dependabot.yml` | Automated update proposals for uv dependencies and GitHub Actions |
| `tests/architecture/test_foundation_configuration.py` | Executable checks for Python support policy, tool configuration, package naming, CI matrix, and import-boundary configuration |
| `docs/development/quality_gates.md` | Canonical local commands and interpretation of infrastructure quality gates |
| `docs/development/third_party_notices.md` | Required license notices for adapted third-party infrastructure configuration |

The uv lock file is listed as the canonical dependency-lock owner but remains pending generation and commit.
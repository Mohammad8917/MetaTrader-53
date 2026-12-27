# File and package manifest

This manifest inventories maintained paths and their canonical owners. Update it in the same change as any package/file addition, move, rename, or removal. Each maintained Python package must have one primary responsibility, explicit interfaces and consumers, dependency declarations, test boundary, and evidence location.

Do not duplicate the normative requirement register in MT5-HUMAN-FOUNDATION.

## Engineering infrastructure ownership

| Path | Sole responsibility |
|---|---|
| `pyproject.toml` | Canonical Python project metadata, dependency groups, build backend, and tool configuration |
| `.python-version` | Local default CPython interpreter version; CI matrix selection overrides it explicitly |
| `uv.lock` | uv-generated, hash-pinned dependency resolution; committed and never edited manually |
| `.gitattributes` | Repository-wide text and line-ending normalization |
| `.github/workflows/ci.yml` | Required Windows/Python CI, quality gates, security checks, and build validation |
| `.github/workflows/codeql.yml` | Scheduled and change-triggered CodeQL analysis |
| `.github/dependabot.yml` | Automated update proposals for uv dependencies and GitHub Actions |
| `tests/architecture/test_foundation_configuration.py` | Executable checks for Python support policy, committed lock, tool configuration, package naming, CI matrix, and import-boundary configuration |
| `docs/development/quality_gates.md` | Canonical local commands and interpretation of infrastructure quality gates |
| `docs/development/third_party_notices.md` | Required license notices for adapted infrastructure and third-party dependencies |
| `docs/research/public_component_assessment.md` | Evidence-based public component selection, licensing, exclusions, and compatibility decisions |
| `docs/product/terminal_discovery_requirements.md` | Local terminal, broker, account-currency, and instrument discovery contract |
| `docs/product/human_chart_operation_requirements.md` | Human-style MT5 chart interaction, capture, calibration, drawing, and verification |
| `docs/product/multi_timeframe_analysis_requirements.md` | Multi-timeframe market-structure, confluence, and abstention requirements |
| `docs/architecture/terminal_and_chart_interaction.md` | Sole ownership and boundaries for terminal observation and chart UI automation |
| `src/metatrader/domain/market_data/terminal_context.py` | Validated broker, terminal, account-currency, and instrument metadata models |
| `src/metatrader/application/ports/terminal_observation.py` | Read-only terminal observation contract |
| `src/metatrader/application/ports/chart_interaction.py` | Chart capture and bounded mouse/keyboard interaction contract |
| `tests/unit/test_terminal_context.py` | Unit tests for terminal, broker, currency, and instrument invariants |
| `tests/unit/test_chart_interaction.py` | Unit tests for chart capture and screen-coordinate contracts |

The committed lock remains unchanged in this change. Public GUI/vision dependencies are candidates only until their exact versions install and pass the Windows 3.13/3.14/3.15 matrix; do not imply they are already installed.

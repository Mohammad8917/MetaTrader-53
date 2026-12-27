# MetaTrader-53

Windows-first desktop application scaffold. Product implementation remains deferred until the engineering foundation and its verification gates are proven.

The repository now defines its Python project metadata, dependency groups, strict static-analysis settings, architecture-boundary checks, Windows CI matrix, security scanning, and reproducible build workflow. Runtime dependencies remain empty until an approved product requirement owns each dependency.

CI is configured for Windows and CPython 3.13, 3.14, and 3.15. Configuration presence is not compatibility evidence: no Python/Windows support claim is accepted until every required matrix leg passes on the exact commit and its run evidence is recorded.

Project-specific scope and architecture live under `docs/`. Normative engineering policy remains owned by [MT5-HUMAN-FOUNDATION](https://github.com/Mohammad8917/MT5-HUMAN-FOUNDATION).
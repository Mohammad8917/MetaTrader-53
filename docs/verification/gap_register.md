# Verification and implementation gap register

This register separates verified foundation behavior from product capabilities that still need implementation or real-environment proof. A configured requirement, directory, protocol, mock test, or successful import is not evidence that a real MT5 capability works.

## Baseline and status meanings

- Latest verified source commit: `67143d93e4114a5230f22c43e55b5a8e6c242263` on `upgrade/windows-chart-capture-mainline`; PR [#4](https://github.com/Mohammad8917/MetaTrader-53/pull/4) remains open and unmerged. Subsequent commits in this documentation refresh do not change source code.
- Main branch baseline remains `7b0b51a48e8ff3679e17dffe80da89b80e9808d4`; none of these candidate changes are on `main`.
- Latest full Windows CI: [run 52302075330](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52302075330), successful on source commit `67143d93e4114a5230f22c43e55b5a8e6c242263`, on CPython 3.13.17, 3.14.11, and 3.15.3, plus security/build validation.
- Candidate test result: 259 passed on each Python version; 100.00% statement and branch coverage (878 statements, 344 branches, zero misses).
- CodeQL [run 52302075271](https://github.com/Mohammad8917/MetaTrader-53/actions/runs/52302075271) succeeded on that same exact source commit.
- `PROVEN` means the exact stated test or workflow passed at the cited commit.
- `IMPLEMENTED / NOT LIVE-VERIFIED` means code or a contract exists but real external behavior has not been demonstrated.
- `NOT IMPLEMENTED` means product code is absent.
- `DEFERRED` means a candidate exists but has not passed architecture, dependency, security, and acceptance gates.
- `BLOCKED` means required real-terminal or representative data evidence is unavailable.

The 100% coverage result applies only to the exact candidate source and deterministic adapter/unit tests. It is not live MT5 proof, complete product coverage, trading-analysis validation, or production readiness.

## Proven foundation

| ID | Area | Status | Evidence |
|---|---|---|---|
| INF-001 | CPython 3.13/3.14/3.15 on Windows | PROVEN for candidate source commit | CI run 52302075330; all three matrix legs passed |
| INF-002 | Locked dependency installation, Ruff, strict mypy, import boundaries | PROVEN for candidate source commit | CI run 52302075330; each matrix leg passed |
| INF-003 | Statement and branch coverage for candidate source | PROVEN | CI run 52302075330; 100.00%, 878 statements and 344 branches per matrix leg |
| INF-004 | pip-audit, Bandit, distribution build | PROVEN for candidate source commit | CI run 52302075330; security/build job passed |
| DOM-001 | Terminal/broker/instrument domain invariants | PROVEN for current model | Unit tests and 100% coverage; connection state is tri-state; disconnected/unknown cannot claim account data or instruments; precision can remain unknown |
| MAP-001 | Pure mapping of already-extracted MT5 metadata into domain models | PROVEN with deterministic fixtures only | `metadata_mapper.py`, 100% coverage, tests for exact symbol identity, currencies, precision, missing data and sensitive-field exclusion |
| PORT-001 | Terminal observation port has only read methods | PROVEN at contract level | `tests/unit/test_terminal_observation.py` |
| PORT-002 | Chart interaction port exposes only bounded chart actions | PROVEN at contract level | `tests/unit/test_terminal_observation.py` and `test_chart_interaction.py` |
| GUI-001 | pywinauto, MSS, NumPy, OpenCV headless install/import on all supported Python versions | PROVEN for installation/import only | CI run 52302075330; actual `mss.tools.to_png` output is also decoded in a unit test; no live MT5 capture is implied |

## Terminal and broker discovery

| ID | Required capability | Status | Required proof before acceptance |
|---|---|---|---|
| TERM-001 | Identify the MT5 process, executable path, process instance and main window | IMPLEMENTED / NOT LIVE-VERIFIED; product/build identification remains open | The adapter matches the exact normalized executable path and records PID, HWND and 64-bit process creation time; it connects UIA by PID and revalidates identity before/after capture. Fake-based Windows CI proves deterministic logic only. Live MT5 process/build and stable chart-selector acceptance remain open. |
| TERM-002 | Read connected state, broker company, trade server, and account currency | MAPPING ONLY / NOT LIVE-VERIFIED | Connect approved read-only adapter to the real terminal; compare each field with terminal/account UI; test disconnected, missing, and ambiguous account states |
| TERM-003 | Enumerate the complete broker symbol catalogue and inspect exact symbol specifications | MAPPING ONLY / NOT LIVE-VERIFIED | Compare API catalogue count/names with terminal; include hidden/custom/non-FX symbols, suffixes, prefixes, disabled symbols, and incomplete metadata |
| TERM-004 | Preserve base/profit/margin/quote currency distinctions and unknown precision | DOMAIN + MAPPER PROVEN, SOURCE NOT LIVE-VERIFIED | Verify real API payload mapping; never infer quote currency from profit currency or symbol text; keep missing digits/point/tick/contract values unknown |
| TERM-005 | Capture trading-session schedules and broker timezone semantics | BLOCKED / RESEARCH REQUIRED | Verify whether the chosen read API exposes schedules, not merely session activity counters; otherwise do not compute session-boundary levels from guesses |
| TERM-006 | Freshness, provenance, reconnect and terminal-switch handling | NOT IMPLEMENTED | Timestamped snapshots; stale-data, terminal-switch, reconnection, and identity-change tests |
| TERM-007 | Official MetaTrader5 Python API compatibility | DEFERRED SIDECAR CANDIDATE | PyPI 5.0.6231 is MIT; published Windows wheels are CPython 3.13/3.14, not 3.15, and have no PyPI provenance attestation. A separately locked Python 3.14 sidecar needs IPC isolation, method allowlist, dependency/security review, and live MT5 acceptance. |
| TERM-008 | Launch MT5 when absent; restore, resize and reposition the verified terminal window | NOT IMPLEMENTED | Add a separate lifecycle/window-placement owner; require exact executable/process identity, bounded startup deadline, verified restored state and read-back geometry. Do not mix these mutations into the read-only capture adapter. Test already-running, closed, minimized, multiple-instance, launch failure and monitor/DPI cases. |

### API-specific non-inference constraints

The official Python API documents `terminal_info()`, `account_info()`, `symbols_get()`, and `symbol_info()`. The account tuple is broader than the product's needs and must be filtered before serialization. Login/account identifiers and balances must not enter the domain snapshot or logs. The documented symbol currency properties are base, profit, and margin; a separate authoritative quote-currency field is not documented. No conversion between these concepts is permitted without a separately proven instrument classification.

## Chart observation and Windows interaction

| ID | Required capability | Status | Required proof before acceptance |
|---|---|---|---|
| CHART-001 | Discover and verify the MT5 process/window and visible chart identity | IMPLEMENTED / NOT LIVE-VERIFIED | Adapter connects only to an already-running executable-scoped terminal, uses UIA discovery, unique visible, non-minimized main-window selection, chart-title parsing, and fail-closed ambiguity handling. It never launches or changes terminal/window state during observation. The prior user-run diagnostic did not establish UIA chart identity or stable bounds: it reported a visible Win32 AfxFrameOrView140su HWND 788204 at (28,143,892,461), a hidden Edit HWND 722588, and a 1366×768 full-display capture; DPI was not reported. It did not provide chart title, UIA AutomationId/ClassName, Workspace pane bounds, or chart-to-pixel correspondence. The current title-based selector is therefore provisional; run a focused UIA tree/Workspace diagnostic before marking PROVEN. Conservative top-level Z-order and UIA child-overlay checks are implemented and unit-tested; the title-based UIA chart selector remains provisional because no stable AutomationId/class-level selector has been verified on live MT5; live verification remains open |
| CHART-002 | Capture a single chart workspace with unambiguous symbol/timeframe provenance | IMPLEMENTED / NOT LIVE-VERIFIED | Adapter captures the UIA Workspace pane only when exactly one visible chart identity exists; multi-chart workspaces fail closed even if one chart is focused. It revalidates main-window visibility/minimized state, chart identity and Workspace geometry after capture; serializes capture transactions with a process-local non-blocking lock; records `captured_at` immediately after MSS returns; and checks MSS dimensions, PNG IHDR metadata, chunk ordering and CRCs, and OpenCV-decoded dimensions/channel shape. It returns `capture_scope="workspace"`; `viewport` is the Workspace capture rectangle, not the plot-area rectangle. This prevents a composite Workspace screenshot from being mislabeled as one focused chart. Pixel-perfect occlusion proof, application-manifest DPI integration, plot-area extraction, and live MT5 acceptance remain open; the adapter accepts negative virtual-desktop origins only when the Workspace rectangle is contained in exactly one reported physical monitor; execute and visually inspect the exact adapter capture before marking PROVEN |
| CHART-003 | Reliably read visible symbol, timeframe, price/time axis labels | DEFERRED OCR | Benchmark candidate OCR engines on representative MT5 themes, fonts, zooms, languages, and DPI; report per-field error rates |
| CHART-004 | Verify focus, tool activation, click/drag, cancellation and safe failure | PORT ONLY | End-to-end Windows interaction tests; force focus loss, modal dialogs, stale chart, reconnect, and wrong tool conditions |
| CHART-005 | Recover from zoom, pan, resize, DPI, symbol, timeframe, and scale changes | NOT IMPLEMENTED | Per-Monitor V2 is a capture precondition; package-manifest/bootstrap integration and invalidation tests must prove old calibration cannot be reused after every geometry or DPI change |
| CHART-006 | Capture and verify post-interaction screenshot | NOT LIVE-VERIFIED | Demonstrate a new screenshot after every gesture; visual detection must independently confirm result |
| CHART-007 | Detect top-level and UIA child overlays intersecting the captured Workspace | IMPLEMENTED / NOT LIVE-VERIFIED | Win32 Z-order traversal checks topmost and non-topmost bands, visible state, DWM cloaking and extended-frame bounds; UIA Window/Dialog/Menu/ToolTip overlays are checked before and after capture. Verify against real MT5 with topmost windows, owned dialogs, tooltips, menus, hidden/cloaked windows, and multi-monitor/DPI conditions; bounding-rectangle checks are conservative and not pixel-perfect |
| CHART-008 | Identify plot-area bounds inside a Workspace capture | NOT IMPLEMENTED | Define an independent plot-area detector using stable UIA semantics or validated image geometry; test multiple MT5 themes, toolbars, chart tabs, side panels, axis labels, and resize/DPI changes. Never treat Workspace bounds as plot-area bounds |
| CHART-009 | Verify a stable semantic selector for the MT5 chart control | NOT LIVE-VERIFIED | The current selector relies on visible UIA Window controls and chart-title parsing. Inspect real MT5 UIA trees across supported builds/locales and establish stable AutomationId/ClassName/control-type evidence; reject unsupported or ambiguous layouts instead of treating title parsing as production identity proof |
| CHART-010 | Hide One-Click Trading BUY/SELL panel only during screenshot capture, then restore its prior state | NOT IMPLEMENTED / NATIVE API VERIFIED | MQL5 exposes `CHART_SHOW_ONE_CLICK` through `ChartGetInteger`/`ChartSetInteger`; changes are asynchronous, so redraw and read-back verification are required. Capture the original state, hide, verify hidden, capture, restore the exact original state, and verify restoration. Keep terminal-wide and per-program automated trading disabled; no trade API may exist in the helper. Fail closed if hide/restore cannot be proven. |

## Chart geometry and drawing

| ID | Required capability | Status | Required proof before acceptance |
|---|---|---|---|
| GEO-001 | Decimal price axis and linear/log transforms | REQUIREMENT ONLY | Unit/property tests, positive-only log domain, round-trip tolerances, extreme values |
| GEO-002 | elapsed_time and bar_slots as separate time models | REQUIREMENT ONLY | Gap/weekend/session fixtures; forward/inverse mapping and bar-index alignment |
| GEO-003 | Multi-point calibration and residual error | NOT IMPLEMENTED | Calibrate from independent axis/crosshair anchors; publish residuals and refuse extrapolation |
| DRAW-001 | Drawing primitives, stable time/price anchors, constraints | NOT IMPLEMENTED | Geometry invariants and viewport/scale transformation tests |
| DRAW-002 | Select, move, edit, save and restore drawings | NOT IMPLEMENTED | Interaction, persistence, lifecycle and recovery tests |
| DRAW-003 | Tool choice based on analytical task/regime | NOT IMPLEMENTED | Deterministic regime fixtures and explicit abstention when evidence is insufficient |
| DRAW-004 | Post-draw pixel/anchor verification and rollback | NOT IMPLEMENTED | Real MT5 acceptance test; compare intended and observed anchors within declared tolerances; undo/delete on mismatch |

## Market data and analysis

| ID | Required capability | Status | Required proof before acceptance |
|---|---|---|---|
| DATA-001 | Read OHLC/time/volume history from the connected local terminal | NOT IMPLEMENTED | Exact symbol/timeframe, timezone, ordering, gaps, duplicate bars, stale history and forming-candle tests |
| MTF-001 | Align M1 through MN1 by broker-server timestamps | REQUIREMENT ONLY | Session-gap and daylight-saving fixtures; no simplistic timeframe-ratio assumptions |
| MTF-002 | Confirm swings/BOS/CHoCH only when knowable | REQUIREMENT ONLY | Future-data perturbation tests and immutable event-time replay |
| MKT-001 | Trend/range regime, HH/HL/LH/LL, equal highs/lows and sweeps | NOT IMPLEMENTED | Deterministic fixtures, independently reviewed definitions and causal tests |
| SR-001 | Support/resistance and supply/demand zones with explainable strength | NOT IMPLEMENTED | Independent touch counting, rejection/recency/volatility/confluence evidence; no double counting |
| TRADE-ANALYSIS-001 | Entry/SL/TP proposals and invalidation | NOT IMPLEMENTED | Tick-size/digits/quote-side tests, structural stop/target evidence, risk/reward assumptions, no-signal cases |
| REPLAY-001 | Historical replay and out-of-sample validation | NOT IMPLEMENTED | Frozen datasets, no-look-ahead perturbation, regime-stratified error analysis, calibration and reproducibility |
| CONF-001 | Confidence calibration and abstention | REQUIREMENT ONLY | Out-of-sample calibration, sample sizes/error bars, conflict handling and explicit no-signal behavior |

## Security, runtime, and release

| ID | Required capability | Status | Required proof before acceptance |
|---|---|---|---|
| SEC-001 | No automated order/position/account mutation | PROVEN AT CURRENT PORT AND MAPPER BOUNDARY ONLY | Keep protocol allowlists; static scan and tests must reject order APIs if a MetaTrader package/sidecar is introduced |
| SEC-002 | No credentials or account identifiers in domain, IPC, logs, or persistence | PARTIAL / MAPPER TESTED | Expand tests across all models, adapter payloads, subprocess arguments, logs and persistence |
| SEC-003 | Local-only operation; no cloud vision or external market feed | ARCHITECTURE CONSTRAINT | Dependency audit, network-egress review and runtime integration tests |
| PLAT-001 | Supported Windows editions/builds/architecture | NOT FULLY DECLARED | Define and test minimum Windows version, x64 architecture, monitor/DPI conditions and terminal build range |
| REL-001 | Adapter lifecycle, capture serialization, timeouts, cancellation, thread affinity and shutdown | PARTIAL / NOT LIVE-VERIFIED | A process-local non-blocking lock serializes capture transactions across adapter instances; main-window visibility/minimized state is rechecked before and after MSS; `captured_at` is recorded immediately after acquisition. Hard deadlines/cancellation for synchronous UIA/COM calls, STA thread-affinity ownership, hung-call recovery, restart and shutdown acceptance remain open |

## External component decisions

- Selected and pinned: pywinauto (sole Windows input owner), MSS (local screenshot capture), NumPy (in-memory byte-buffer bridge), and OpenCV headless (PNG validation and local image processing). Installation/import and deterministic encoder/decoder tests are not real-terminal proof.
- Deferred: OCR. No engine is selected until accuracy is measured on representative MT5 screenshots.
- RapidOCR 3.10.1 is Apache-2.0 and ships a 27.3 MB pure-Python wheel containing small models, but its documented default inference engine requires ONNX Runtime separately. PyPI classifiers reach Python 3.13 only, and the wheel has no provenance attestation. Official ONNX Runtime Windows wheel support observed at review time reaches CPython 3.14, not 3.15. An unofficial third-party CPython 3.15 build is linked from the upstream issue, but it is not an upstream release and is excluded pending independent reproducibility and provenance review; RapidOCR therefore remains deferred from the main Python 3.15 runtime.
- Tesseract 5.5.6 is an Apache-2.0 OCR engine and its fast trained data is Apache-2.0. The official 5.5.6 release includes a Windows x64 installer, but its release notes state that it is unsigned and may trigger SmartScreen. The `pytesseract` wrapper is Apache-2.0 and pure Python but requires a separately installed Tesseract executable and Pillow. No Tesseract binary is selected or installed.
- Deferred: official MetaTrader5 package in a local Python 3.14 sidecar. Do not add it to the main Python 3.15 runtime. Its API includes operations beyond the product's read-only scope, so a strict method allowlist and separate process boundary are mandatory.
- Rejected for reuse: public trading strategy/indicator code with look-ahead risk, incompatible licenses, or no reuse license. No third-party strategy code has been copied into this repository.

## Completion rule

A row can move to `PROVEN` only when the exact code and tests exist, the exact commit is read back, relevant automated checks pass, and any real-terminal requirement has been exercised against a controlled Windows MT5 installation. Mock tests and CI without MT5 can prove deterministic adapter behavior, not broker/terminal compatibility. Never mark the project production-ready while a required product row remains unimplemented, blocked, or unproven.

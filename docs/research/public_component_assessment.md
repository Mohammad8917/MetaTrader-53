# Public component assessment

Assessment date: 2026-12-27. The goal is to select only components that materially support local MetaTrader 5 terminal discovery, chart observation, human-style mouse/keyboard interaction, and chart-image analysis. Public availability is not evidence of correctness. No trading strategy, broker credentials, account state, or external market feed is imported.

## Selected desktop toolchain

| Project | License | Evidence reviewed | Decision |
|---|---|---|---|
| [pywinauto](https://github.com/pywinauto/pywinauto) | BSD-3-Clause | Windows Win32/UI Automation backends; control discovery; mouse and keyboard input; stable 0.6.9 | Selected as the sole Windows GUI/input owner; exact matrix installation/import is mandatory. |
| [Python MSS](https://github.com/BoboTiG/python-mss) | MIT | Pure-Python screen capture, thread-safe, zero runtime dependencies; release 10.2.0 | Selected for local chart-region capture. |
| [OpenCV Python headless](https://github.com/opencv/opencv-python) | Apache-2.0; bundled third-party notices apply | Release 5.1.0.95 publishes Windows `cp37-abi3` wheels, compatible with later CPython versions using the stable ABI | Selected for local image preprocessing and geometric/visual checks. Headless flavor avoids a second GUI framework. |

These packages are pinned in the optional `desktop` extra and installed by all Windows CI matrix legs. No package source is copied into `src/`; package licenses remain with their distributions. Pywinauto is the only mouse/keyboard owner; do not combine it with PyAutoGUI.

MSS 10.2.0 introduces the unified `mss.MSS` class and deprecates the `mss.mss()` factory. New adapter code must construct `MSS()` directly, capture a bounded region with `grab()`, and encode the returned RGB bytes with `mss.tools.to_png()`. The selected pinned version is already 10.2.0; no dependency upgrade or additional image library is needed. See the [MSS 10.2.0 release notes](https://python-mss.readthedocs.io/stable/release-history/v10.2.0.html), [API reference](https://python-mss.readthedocs.io/stable/api.html), and [region-capture examples](https://python-mss.readthedocs.io/v10.2.0/examples.html).

## Rejected or deferred projects

| Project | Reason not imported |
|---|---|
| [PyAutoGUI](https://github.com/asweigart/pyautogui) | Duplicates pywinauto's mouse/keyboard ownership; its documentation notes primary-monitor limitations and its published release metadata is materially older. A second input engine would create conflicting coordinate and focus behavior. |
| [Official MetaTrader5 Python package](https://pypi.org/project/MetaTrader5/) | MIT on PyPI; release 5.0.6231 exposes official terminal/account/symbol metadata APIs. Its Windows wheels cover CPython 3.13 and 3.14, not 3.15, and the published wheels have no PyPI provenance attestation. Do not import it into the main runtime. A strictly read-only CPython 3.14 sidecar is the preferred candidate for authoritative metadata, but remains deferred until a separate lock, process/IPC isolation, allowlist tests, and live-terminal acceptance exist. |
| [PTHAICAP/mt5-python-bridge](https://github.com/PTHAICAP/mt5-python-bridge) | MIT licensed and contains useful reconnection/symbol-resolution tests, but it includes order execution/retry behavior and documents Python 3.10–3.12. The execution surface and runtime range do not match this read-only 3.13–3.15 product. No code copied. |
| [joshyattridge/smart-money-concepts](https://github.com/joshyattridge/smart-money-concepts) | MIT licensed and includes indicator tests, but its swing/FVG calculations use negative shifts into future bars. Public issue #101 documents look-ahead bias. Historical expected-output tests do not neutralize this causal defect. Do not import its algorithms or claim its signals are reliable. |
| [GeneralTradingSarl/Smart-Money-Concepts](https://github.com/GeneralTradingSarl/Smart-Money-Concepts) | The MQL5 port declares CC BY-NC-SA 4.0 and explicitly limits reuse to non-commercial purposes with ShareAlike obligations. Do not copy code into this project. Its published parity claims are not independently reproduced here. |
| [Alexlxy1201/mql5-tradecore-indicators](https://github.com/Alexlxy1201/mql5-tradecore-indicators) | The inspected repository does not publish an open-source license. No source reuse permitted on the evidence available. |
| [FXDavid-OffbeatForex/SRLines](https://github.com/FXDavid-OffbeatForex/SRLines) | The inspected repository does not publish a reuse license and has a very small visible history. No source reuse permitted on the evidence available. |
| [MegaJoctan/StrategyTester5](https://github.com/MegaJoctan/StrategyTester5) | MIT licensed, but its primary purpose is strategy simulation/backtesting, not on-screen chart interaction or read-only broker discovery. Defer until a separately scoped backtesting subsystem is approved. |

## Important platform compatibility finding

The official MetaTrader5 5.0.6231 package is listed as MIT on PyPI and provides `terminal_info()`, `account_info()`, `symbols_get()`, and `symbol_info()` for local terminal metadata. Its published Windows wheels are CPython 3.13 and 3.14 only; there is no CPython 3.15 wheel, and PyPI reports no provenance attestation for the release. The main application must not import it directly. The preferred candidate is a separately locked Python 3.14 local sidecar exposing only a small read-only allowlist. It must call `initialize(path)` only after the Windows adapter verifies the running terminal path; it must not call `login`, symbol-selection mutation, order, position, or account-modification functions. The sidecar is not yet implemented or approved for operational use. See the [official terminal API](https://www.mql5.com/en/docs/python_metatrader5/mt5terminalinfo_py), [account API](https://www.mql5.com/en/docs/python_metatrader5/mt5accountinfo_py), [symbol enumeration](https://www.mql5.com/en/docs/python_metatrader5/mt5symbolsget_py), [symbol specification](https://www.mql5.com/en/docs/python_metatrader5/mt5symbolinfo_py), and [PyPI package metadata](https://pypi.org/project/MetaTrader5/).

## OCR engine assessment

OCR is not selected yet because no representative MT5 screenshot corpus has been measured. Two candidates were checked:

| Candidate | License and current evidence | Constraint / decision |
|---|---|---|
| [RapidOCR](https://pypi.org/project/rapidocr/) 3.10.1 | Apache-2.0; 27.3 MB pure-Python wheel bundles small detection/classification/recognition models | The inference engine is separate; default use expects ONNX Runtime. PyPI classifiers currently stop at Python 3.13, and ONNX Runtime Windows wheels do not yet cover regular CPython 3.15. No provenance attestation. Defer to a separately tested Python 3.14 worker if needed. |
| [Tesseract](https://github.com/tesseract-ocr/tesseract) 5.5.6 + [pytesseract](https://pypi.org/project/pytesseract/) 0.3.13 | Engine and fast trained data are Apache-2.0; wrapper is Apache-2.0 and pure Python | The engine is a separate native executable. The official 5.5.6 release includes a Windows x64 installer, but it is unsigned and may trigger SmartScreen. Do not install or bundle it until binary provenance/signing and deployment are resolved. |

The RapidOCR maintainers document that the inference engine is installed separately and that the bundled wheel includes small models. The pure-Python RapidOCR wheel itself is tagged for all Python 3 versions, but its default ONNX Runtime engine has official Windows wheels only through CPython 3.14 at this review; an unofficial third-party CPython 3.15 wheel is linked from the upstream issue but is not an upstream release and is excluded. Tesseract 5.5.6 does include an official-release Windows x64 installer, but the release explicitly says it is unsigned and may trigger SmartScreen. These are supply-chain/deployment constraints, not OCR-accuracy judgments. Neither engine has been tested on actual MT5 chart axes. [RapidOCR install guide](https://rapidai.github.io/RapidOCRDocs/main/en/install_usage/rapidocr/install/), [RapidOCR PyPI metadata](https://pypi.org/project/rapidocr/), [ONNX Runtime Python 3.15 wheel issue](https://github.com/microsoft/onnxruntime/issues/33271), [Tesseract 5.5.6 release](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.6), [Tesseract Windows installation guidance](https://tesseract-ocr.github.io/tessdoc/Installation.html).

## Analytical integrity findings

The public Smart Money Concepts Python implementation uses future-bar shifts in swing and fair-value-gap calculations. This is look-ahead, so the apparent historical signal timestamp is not necessarily the time when the signal was knowable. This project will implement causal confirmation rules independently: a swing is not confirmed until its right-side bars have closed; live-candle evidence remains provisional; confirmed history must not repaint. Every algorithm must have deterministic fixtures, future-data perturbation tests, and replay tests before it can be accepted.

No public repository reviewed here proves that its outputs equal the judgment of a trader with 10–15 years of experience. That standard must be approached through explicit rules, provenance, independent replay, out-of-sample validation, error analysis, and disciplined abstention—not marketing claims or star counts.

## Post-install compatibility note

The pinned stable pywinauto 0.6.9 package installs and imports on all three supported Windows CPython versions in CI. Its import emits one non-failing upstream `SyntaxWarning` in `pywinauto.keyboard.py` for an invalid escape sequence (`\\;`). The warning is not hidden; monitor upstream and replace the pin only with a stable release that passes the same matrix. Import success does not establish real-terminal UI correctness.


## Additional high-level source review (2026-12-27)

| Candidate | License / inspected scope | Decision |
|---|---|---|
| [QuantConnect Lean](https://github.com/QuantConnect/Lean) | Apache-2.0. Reviewed `PivotPointsHighLow.cs` and its indicator tests at commit `b8e3449b351389bdec58cd12b4c8995c02cef98e`. | Its earlier symmetric-window adaptation was superseded and removed from the current source tree in favor of a detector with asymmetric windows and explicit plateau semantics. The old revision remains in Git history; its attribution and Apache-2.0 license are retained in third-party notices. |
| [TradingView Lightweight Charts](https://github.com/tradingview/lightweight-charts) | Apache-2.0. Reviewed price-scale conversions and time-scale model. It is a complete canvas chart engine with its own coordinate, autoscale, margins, and rendering state. Its logarithmic conversion intentionally supports signed/near-zero values through offsets. | Not imported. Its rendering internals do not control the real MT5 chart, and its signed logarithmic semantics conflict with this project's explicit positive-only log-scale contract. The separation of scale modes and forward/inverse conversion responsibilities is useful architectural reference only. |
| [PyIndicators](https://github.com/coding-kitties/PyIndicators) | MIT. Reviewed the market-structure pivot detector and swing-structure implementation. | Rejected for market-structure reuse: the reviewed batch pivot detector examines right-side future bars, writes the pivot flag at the historical center index, and its downstream loop can consume that pivot at that earlier index. This backdates knowledge and is look-ahead bias. Its broader indicator set and dependency stack are not imported. |
| [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) | LGPL-3.0; Rust-native event-driven trading engine. | Not copied into this Python desktop application; license and runtime integration costs are disproportionate to the isolated chart-analysis primitives needed here. |
| [backtesting.py](https://github.com/kernc/backtesting.py) | AGPL-3.0. | Not copied; the copyleft obligations and backtesting-centric scope do not match this product's runtime boundary. |
| [vectorbt](https://github.com/polakowo/vectorbt) | Repository API reports `NOASSERTION` for the inspected repository license metadata. | No source reuse without a clear, verifiable license grant. |



| [ta4j](https://github.com/ta4j/ta4j) | Source files declare SPDX MIT; `pom.xml` and README also declare MIT. The GitHub API reports `NOASSERTION` and the inspected tree lacks a root LICENSE file; this metadata discrepancy is documented. Reviewed `FractalDetectionHelper`, `RecentFractalSwingHighIndicator`, their tests, and `AUTHORS` at commit `f56c651c2c369ca920c844e51321bd7990009ac9`. | Adapted only the causal fractal confirmation and plateau-resolution semantics. The new Python detector supports asymmetric left/right windows, a bounded equal-price plateau, deterministic midpoint selection, Decimal OHLC, event-time confirmation, and streaming bounded memory. The upstream Elliott-wave/concurrency/cache framework is not copied. The exact upstream files, commit, SPDX evidence, attribution reference, and license are recorded in `third_party_notices.md`. |

| [trendln](https://github.com/GregoryMorse/trendln) | MIT, explicit `LICENSE` with Copyright (c) 2019 Gregory Morse. Reviewed `get_horizontal_levels`, `get_extrema`, and deterministic tests at commit `82dcb119a667f1a1ef5dd8e5a55624236e56973d`. | Not imported as-is. The inspected horizontal clustering uses binary floating-point and a running-mean relative tolerance; its output is mainly mean price and touch count. It does not establish rejection quality, recency decay, volatility normalization, independent zone boundaries, timeframe confluence, or no-look-ahead event timing. Its broader module has legacy style and optional scientific/plotting dependencies. It is a research reference only; any later adaptation must replace these limitations and use Decimal/tick-aware tolerances. |



| ta4j `ProminenceSwingDetector` and recent prominence indicators | Source files declare SPDX MIT; same upstream license-metadata caveat as above. Reviewed `ProminenceSwingConfig`, `AbstractRecentProminenceSwingIndicator`, `RecentProminenceSwingHighIndicator`, `RecentProminenceSwingLowIndicator`, and the detector tests at commit `f56c651c2c369ca920c844e51321bd7990009ac9`. | Strong next-stage candidate: bounded left/right baselines, equal-plateau handling, confirmation bars, and ATR-scaled prominence. Do not copy the full detector wrapper: it includes Java indicator caches, weak-reference lifecycle, locks, mutation snapshots, and Elliott-wave dependencies. Consider only the pure prominence calculation after porting ATR to Decimal and proving prefix stability, causal event time, and deterministic replay. Not yet imported. |

| ta4j `SlopeChangeSwingDetector` | Source declares SPDX MIT. Reviewed `SlopeChangeSwingDetector.java`, `SlopeChangeConfig.java`, and its tests at the same exact commit. | Strong candidate for rounded turns: compares adjacent rolling least-squares slopes, requires direction persistence, selects the extreme within the transition interval, and filters reversal magnitude with ATR. The candidate bound keeps all inspected bars at or before the requested evaluation index; tests include prefix/complete-history consistency. Not yet imported. A Python adaptation must use Decimal-safe regression/ATR, preserve event-time confirmation, and pass future-perturbation and replay tests. |


The selected pivot primitive is deliberately a small causal building block, not a claim of elite analysis. The next analytical layers—swing sequencing, BOS/CHoCH, support/resistance zone clustering, volatility-normalized strength, multi-timeframe confluence, and Entry/SL/TP evidence—must be separately specified and tested against time-of-knowledge, replay, and out-of-sample criteria. No candidate's marketing claims or star count are treated as proof of trading quality.

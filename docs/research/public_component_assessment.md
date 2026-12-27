# Public component assessment

Assessment date: 2026-12-27. The goal is to select only components that materially support local MetaTrader 5 terminal discovery, chart observation, human-style mouse/keyboard interaction, and chart-image analysis. Public availability is not evidence of correctness. No trading strategy, broker credentials, account state, or external market feed is imported.

## Selected desktop toolchain

| Project | License | Evidence reviewed | Decision |
|---|---|---|---|
| [pywinauto](https://github.com/pywinauto/pywinauto) | BSD-3-Clause | Windows Win32/UI Automation backends; control discovery; mouse and keyboard input; stable 0.6.9 | Selected as the sole Windows GUI/input owner; exact matrix installation/import is mandatory. |
| [Python MSS](https://github.com/BoboTiG/python-mss) | MIT | Pure-Python screen capture, thread-safe, zero runtime dependencies; release 10.2.0 | Selected for local chart-region capture. |
| [OpenCV Python headless](https://github.com/opencv/opencv-python) | Apache-2.0; bundled third-party notices apply | Release 5.1.0.95 publishes Windows `cp37-abi3` wheels, compatible with later CPython versions using the stable ABI | Selected for local image preprocessing and geometric/visual checks. Headless flavor avoids a second GUI framework. |

These packages are pinned in the optional `desktop` extra and installed by all Windows CI matrix legs. No package source is copied into `src/`; package licenses remain with their distributions. Pywinauto is the only mouse/keyboard owner; do not combine it with PyAutoGUI.

## Rejected or deferred projects

| Project | Reason not imported |
|---|---|
| [PyAutoGUI](https://github.com/asweigart/pyautogui) | Duplicates pywinauto's mouse/keyboard ownership; its documentation notes primary-monitor limitations and its published release metadata is materially older. A second input engine would create conflicting coordinate and focus behavior. |
| [Official MetaTrader5 Python package](https://pypi.org/project/MetaTrader5/) | Useful for local terminal account and symbol metadata, but the currently published Windows wheels cover CPython 3.13 and 3.14 only, with no CPython 3.15 wheel. It is not a chart mouse/keyboard API. Do not put it in the main 3.15 runtime. Reassess a separately tested local sidecar only if UI inspection cannot provide reliable metadata or an official 3.15 wheel appears. |
| [PTHAICAP/mt5-python-bridge](https://github.com/PTHAICAP/mt5-python-bridge) | MIT licensed and contains useful reconnection/symbol-resolution tests, but it includes order execution/retry behavior and documents Python 3.10–3.12. The execution surface and runtime range do not match this read-only 3.13–3.15 product. No code copied. |
| [joshyattridge/smart-money-concepts](https://github.com/joshyattridge/smart-money-concepts) | MIT licensed and includes indicator tests, but its swing/FVG calculations use negative shifts into future bars. Public issue #101 documents look-ahead bias. Historical expected-output tests do not neutralize this causal defect. Do not import its algorithms or claim its signals are reliable. |
| [GeneralTradingSarl/Smart-Money-Concepts](https://github.com/GeneralTradingSarl/Smart-Money-Concepts) | The MQL5 port declares CC BY-NC-SA 4.0 and explicitly limits reuse to non-commercial purposes with ShareAlike obligations. Do not copy code into this project. Its published parity claims are not independently reproduced here. |
| [Alexlxy1201/mql5-tradecore-indicators](https://github.com/Alexlxy1201/mql5-tradecore-indicators) | The inspected repository does not publish an open-source license. No source reuse permitted on the evidence available. |
| [FXDavid-OffbeatForex/SRLines](https://github.com/FXDavid-OffbeatForex/SRLines) | The inspected repository does not publish a reuse license and has a very small visible history. No source reuse permitted on the evidence available. |
| [MegaJoctan/StrategyTester5](https://github.com/MegaJoctan/StrategyTester5) | MIT licensed, but its primary purpose is strategy simulation/backtesting, not on-screen chart interaction or read-only broker discovery. Defer until a separately scoped backtesting subsystem is approved. |

## Important platform compatibility finding

The official MetaTrader5 package's current published Windows wheels are tagged for CPython 3.13 and 3.14, not 3.15. The main application must therefore not import it directly or silently claim uniform 3.15 support through that package. Its documented API can inspect terminal/account/symbol information, but chart interaction and chart object APIs are distinct terminal/MQL5 capabilities. The selected desktop path uses local Windows UI inspection and chart screenshots; a separate, versioned local sidecar is a future option, not part of this change.

## Analytical integrity findings

The public Smart Money Concepts Python implementation uses future-bar shifts in swing and fair-value-gap calculations. This is look-ahead, so the apparent historical signal timestamp is not necessarily the time when the signal was knowable. This project will implement causal confirmation rules independently: a swing is not confirmed until its right-side bars have closed; live-candle evidence remains provisional; confirmed history must not repaint. Every algorithm must have deterministic fixtures, future-data perturbation tests, and replay tests before it can be accepted.

No public repository reviewed here proves that its outputs equal the judgment of a trader with 10–15 years of experience. That standard must be approached through explicit rules, provenance, independent replay, out-of-sample validation, error analysis, and disciplined abstention—not marketing claims or star counts.


## Post-install compatibility note

The pinned stable pywinauto 0.6.9 package installs and imports on all three supported Windows CPython versions in CI. Its import emits one non-failing upstream `SyntaxWarning` in `pywinauto.keyboard.py` for an invalid escape sequence (`\\;`). The warning is not hidden; monitor upstream and replace the pin only with a stable release that passes the same matrix. Import success does not establish real-terminal UI correctness.

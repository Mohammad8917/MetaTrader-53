# Terminal discovery and chart interaction architecture

## Ownership

| Component | Sole responsibility | Forbidden responsibility |
|---|---|---|
| `domain.market_data` | Broker identity, terminal snapshot values, account currency, exact instrument metadata | GUI, terminal I/O, external API calls |
| `application.ports.terminal_observation` | Read-only contract for observing the local terminal and its instrument catalog | Credentials, login, orders, account mutation |
| `adapters.metatrader.metadata_mapper` | Pure allowlisted mapping from already-extracted terminal/account/symbol records into domain models | Terminal I/O, package imports, credential retention, analysis, chart UI |
| `adapters.metatrader` | Translate local terminal-reported identity/specification into domain values | Analysis, chart rendering, trade execution |
| `application.ports.chart_interaction` | Bounded chart capture and chart-only mouse/keyboard contract | Generic desktop macro execution, order entry |
| `adapters.windows` | Windows window/control operations, local screenshots, image preprocessing | Market interpretation, price/time transform rules |
| `domain.chart` | Price/time calibration, forward/inverse transforms, viewport validity | Screen capture or mouse input |
| `domain.analysis` | Causal market-structure and multi-timeframe evidence | Terminal calls, image capture, mouse input |
| `domain.drawing` | Stable anchors and geometric constraints | UI automation or persistence I/O |
| `presentation.desktop` | Present evidence and request approved chart actions | Analysis or trade execution |

No additional package is created for OCR, broker discovery, or chart control until an independently testable responsibility and dependency boundary are demonstrated.

## Local-only data path

The application observes the running MetaTrader 5 desktop and its connected broker context. Screenshots are captured locally and processed locally. No web quote API, remote broker directory, cloud OCR/vision service, or external market-data source is permitted. Every observation carries terminal/window identity, symbol, timeframe, broker-server context, and timestamp where available.

The official MetaTrader5 Python package is not imported by the main process: release 5.0.6231 has Windows wheels for CPython 3.13 and 3.14, but not 3.15. Its official APIs are the preferred candidate for authoritative broker/account/symbol metadata; the Windows UI adapter remains responsible for identifying the already-running terminal and chart interaction. A separately locked CPython 3.14 local sidecar is the proposed isolation boundary, but is not yet implemented or approved. It must receive only a verified terminal executable path, call `initialize(path)` without login parameters, expose a strict read-only allowlist over local IPC, filter account data before serialization, and reject every order/position/account-mutation operation. Its wheel has no published PyPI provenance attestation, which must be recorded in the supply-chain risk assessment.

The current `metadata_mapper` is intentionally pure: it accepts already-extracted mappings and returns validated domain values. It does not establish a terminal connection, enumerate processes, import the MetaTrader5 package, or claim live integration.

## Human-style UI operation

pywinauto is the sole owner of window/control discovery and mouse/keyboard input. MSS captures the UIA pane named `Workspace` (control type `Pane`) within the MT5 main window. Because Workspace pixels are not the same thing as a selected chart-child rectangle, the adapter may attach a symbol/timeframe identity only when exactly one visible chart identity exists. It rejects tiled/multiple-chart workspaces even if one child reports keyboard focus. It re-reads chart identity and Workspace geometry after the screenshot and discards the image if either changed. The chart child rectangle is not used for capture because the current contract captures the whole Workspace pane. Screen coordinates are absolute physical pixels in the Windows virtual-desktop coordinate space; negative origins are valid. The adapter verifies the Workspace rectangle is fully contained in exactly one physical monitor and refuses to guess when it spans displays. It also refuses capture unless the calling thread is Per-Monitor V2 DPI-aware; the packaged application must establish that context in its manifest before any UI Automation work. The Windows capture adapter connects only to an already-running terminal by executable path. It never launches, maximizes, restores, focuses, or otherwise changes the terminal window as part of observation. If the process is absent, the connection fails closed; terminal lifecycle/launch must be an explicit, separately owned operation. It then identifies exactly one visible, non-minimized MetaTrader main window and resolves a chart from its UIA window controls. If multiple visible chart identities exist, it fails closed, regardless of keyboard focus, because the current capture is the entire Workspace pane. It captures the verified Workspace pane rectangle with `mss.MSS` and encodes the returned RGB pixels as PNG. Missing, hidden, or ambiguous workspace panes fail closed. It does not focus the terminal or chart, and it does not change chart zoom, pan, symbol, timeframe, or trading controls. OpenCV headless validates PNG structure and chunk CRCs, decodes the in-memory image through a NumPy byte buffer, and verifies decoded dimensions and three-channel RGB shape. Capture output remains provisional and must not enter the analysis engine until foreground/occlusion proof and live MT5 acceptance are complete. These adapters do not own chart coordinate math or market-analysis rules. No PyAutoGUI dependency is allowed alongside pywinauto.

The chart interaction port exposes only chart navigation, capture, tool selection, click/drag, and cancellation. It does not expose order placement, modification, cancellation, or generic arbitrary keyboard macros. Every gesture is preceded by focus/identity/calibration checks and followed by screenshot-based visual verification.

## Lifecycle and failure policy

The capture adapter verifies the executable-scoped connection to an already-running terminal, unique visible main window, readable chart identity, Per-Monitor V2 DPI awareness, and containment of the Workspace rectangle in exactly one physical monitor. It does not launch or mutate terminal/window state. It does not yet prove foreground ownership or detect every form of visual occlusion; those checks remain mandatory before future mouse/keyboard actions. Any focus loss, terminal reconnect, chart switch, resize, zoom, pan, DPI change, axis change, stale observation, or modal overlay invalidates the relevant state and forces recapture/recalibration. Failure is closed: no guessed broker, symbol, price, time, anchor, or drawing action.

## Compatibility and dependency policy

Domain and application-port packages remain standard-library-only. The main application does not depend on the official MetaTrader5 binary wheel. A sidecar is deferred until its independent lock, IPC/security contract, CI compatibility test, and live-terminal acceptance are complete.

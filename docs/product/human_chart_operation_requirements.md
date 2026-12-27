# Human-style MetaTrader 5 chart operation

## Operating principle

The application works on the actual MetaTrader 5 desktop chart, as a skilled human operator would: identify the active chart, inspect what is visible, navigate timeframes, select a chart tool, move/click/drag with the mouse, use only chart-safe keyboard actions, and inspect the resulting chart again. No external market feed, web quote API, remote chart, or cloud vision service is permitted.

The selected local toolchain has distinct owners: pywinauto for Windows window/control discovery and mouse/keyboard input; MSS for screenshot capture/PNG encoding; NumPy for the in-memory byte-buffer bridge; OpenCV headless for PNG validation and local image processing. Do not add PyAutoGUI as a second input owner. All selected package versions are installed through the `desktop` extra and must pass the Windows Python matrix.

## Pre-action verification

Before any chart action, verify:
- the foreground process and window are the expected MetaTrader 5 terminal;
- the captured Workspace is not overlapped by visible top-level windows or UIA child dialogs, menus, and tooltips; the adapter's conservative Z-order/overlay checks must succeed;
- the exact symbol and timeframe match the analysis request;
- the chart is connected and its latest visible data is fresh enough;
- the current display resolution, monitor, DPI scaling, chart dimensions, zoom, scroll position, and axis scale are known;
- the selected tool is the intended chart tool and no order-entry control has focus.

If any check fails, cancel the action and request a fresh observation. Never send blind keystrokes to an unknown focused window.

## Chart observation and navigation

- Capture the single-chart Workspace locally before analysis and after every state-changing action. The capture scope is explicitly `workspace`; do not assume the Workspace rectangle is the plot-only region. Plot-area bounds must be identified and calibrated independently before price/time mapping.
- Navigate symbols and timeframes through the visible terminal controls. The required initial timeframe set includes M1, M5, M15, M30, H1, H4, D1, W1, and MN1 when the broker/terminal provides them.
- Use top-down analysis: higher timeframes establish major regime and structure; intermediate timeframes establish active zones; lower timeframes refine timing only when context agrees.
- Preserve broker-server time and the visible chart's time axis semantics. Never treat missing bars, weekends, sessions, or chart gaps as equally spaced elapsed time.
- Distinguish completed candles from the currently forming candle. The latter is provisional and cannot confirm a pivot or structure break.
- If the chart does not contain enough visible/history bars for the requested timeframe, abstain rather than supplementing from an external data source.

## Coordinate calibration

The chart-coordinate subsystem owns all price/time-to-screen and inverse transforms. The Windows adapter supplies screenshot dimensions and pointer actions only.

- Calibrate against visible time and price axis labels plus crosshair observations; preserve Decimal price values.
- Support linear and logarithmic price scales; logarithmic calibration is valid only for positive prices.
- Support elapsed-time and bar-slot modes as separate models.
- Calibrate at multiple points and measure residual error; do not extrapolate beyond the calibrated viewport.
- Zoom, pan, timeframe changes, chart resize, DPI changes, symbol changes, or axis-scale changes invalidate the previous calibration.
- Before a drawing gesture, verify that both intended anchors map inside the active chart region and that inverse mapping returns the intended time/price within declared tolerances.

## Mouse/keyboard drawing workflow

1. Re-verify terminal, chart, symbol, timeframe, viewport, and calibration.
2. Activate the exact drawing tool through the visible chart UI.
3. Move the pointer to the first anchor and inspect the preview/crosshair.
4. Execute the minimum required click/drag sequence.
5. Release the mouse and wait for the chart to finish rendering.
6. Capture a new screenshot and independently detect the resulting object/line/zone.
7. Compare rendered endpoints/edges with the intended anchors and tolerances.
8. If the object is missing, malformed, attached to the wrong bars/prices, or outside tolerance, undo/delete it and record a failed interaction. Never mark a gesture successful merely because the mouse API returned.

The UI adapter must not expose order placement, order modification, order cancellation, one-click trading, or arbitrary keyboard macro execution. Only bounded chart-navigation and drawing actions are allowed.

## Failure and abstention

Stop immediately if focus is lost, the active chart changes, the symbol/timeframe is ambiguous, the chart is disconnected, a modal dialog appears, a drawing tool cannot be verified, calibration is invalid, the top-level Z-order cannot be inspected, a visible UIA popup overlaps the Workspace, or the screenshot is occluded. The current overlap checks are conservative and still require live-terminal validation. Do not continue with stale coordinates or guessed anchors.

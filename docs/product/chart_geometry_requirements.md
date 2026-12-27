# Chart geometry requirements

The chart domain owns mathematically correct forward and inverse transformations between domain coordinates and chart coordinates.

- Price values use explicit decimal representation and declared range.
- Price scale is explicitly linear or logarithmic; logarithmic scale accepts positive values only.
- Time positioning distinguishes elapsed real time from bar-slot positioning.
- Elapsed-time mode preserves actual time distances.
- Bar-slot mode preserves mapping among timestamp, candle index, and slot position.
- Forward and inverse transformations are mutually consistent within declared numerical tolerances.
- Calibration, viewport changes, precision, and boundary behavior are explicit and testable.

The drawing domain consumes chart transforms through a contract; it must not implement a competing transform system.

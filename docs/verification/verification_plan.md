# Verification plan

Architecture readiness requires evidence for: one responsibility and accountable owner per package; declared allowed/forbidden dependencies; public contracts, side effects, and resource lifecycle; no prohibited import cycle or dependency inversion; explicit construction and lifecycle ownership; source-based architecture checks or an approved manual evidence method; and ADRs for material decisions.

Verification targets the exact reviewed commit and supported CPython/Windows matrix. A directory tree or documentation statement is not implementation evidence.

## MetaTrader terminal and chart acceptance

- Identify the actual running MetaTrader 5 terminal and connected broker/server from local terminal evidence; never infer broker identity from a symbol name.
- Distinguish broker company/server, account currency, and each instrument's base/profit/margin currencies.
- Preserve exact broker symbol names, including suffixes and prefixes; reject ambiguous fuzzy resolution.
- Prove all terminal and instrument metadata originates from the connected local terminal, with freshness and source timestamps.
- Verify chart symbol/timeframe/window focus before every mouse or keyboard action.
- Recalibrate chart coordinates after zoom, pan, timeframe, window, DPI, or scale changes; test forward/inverse transforms.
- Analyze only observed chart/terminal data. Confirm swing points only after required right-side bars close; prohibit look-ahead and silent repainting.
- Validate multi-timeframe alignment, support/resistance zones, invalidation, and no-signal behavior using deterministic fixtures and independent historical replay.
- Verify each drawing by a new screenshot and measured anchor error. A drawing is not accepted merely because the mouse gesture completed.
- Prohibit automated order placement, modification, cancellation, or account execution in this product scope.

# Chart-analysis requirements

The analysis domain represents evidence, uncertainty, provenance, and invalidation explicitly. Required areas include market regime and trend, confirmed swing structure, support and resistance zones with strength, and evidence-based Entry, Stop Loss, and Take Profit proposals when chart evidence supports them.

Analysis must distinguish confirmed closed-candle facts from provisional live-candle observations. A pivot is not confirmed until the required right-side bars close. No calculation may use future bars, future timestamps, or data unavailable at decision time. Confirmed historical structure must not repaint silently.

The analysis must be multi-timeframe and top-down. Higher timeframes establish regime and major structure; intermediate timeframes establish active swings and zones; lower timeframes refine entry timing only when higher-timeframe context is not contradictory. Time alignment uses broker-server timestamps and explicit timezone semantics. Missing or insufficient history on any required timeframe is a reason to reduce scope or abstain, not fabricate alignment.

Required structural evidence includes higher highs/lows and lower highs/lows, equal highs/lows, confirmed Break of Structure and Change of Character, breakout-versus-wick distinction, liquidity sweeps with close-back-inside confirmation, supply/demand zones, and fair-value gaps where the selected definition is explicit. Previous day/week/month highs and lows and volatility context may be included when derived from the same connected terminal data and session/timezone boundaries are known. Terms such as order block or institutional liquidity must not be presented as directly observed facts; they are model interpretations with explicit rules and limitations.

Support/resistance is represented as price zones with bounded intervals, not falsely precise single-pixel lines. Strength must be explainable from independent touches, rejection quality, recency, impulse away from the zone, volatility-normalized distance, and higher-timeframe confluence. Repeated contacts from one price excursion must not be double-counted. Break, mitigation, and invalidation states are tracked separately.

Entry proposals identify a bounded entry area, triggering evidence, invalidation condition, structural stop reference, volatility buffer, target levels, and risk/reward calculation assumptions. Stop and target prices must respect instrument digits, tick size, and quote convention. These are analytical proposals only; the application must not submit, modify, or cancel orders.

The system must abstain or return no-signal when evidence is insufficient, contradictory, stale, visually occluded, outside validated chart calibration, or missing required timeframe history. Confidence scores must be calibrated against out-of-sample evidence; arbitrary percentages and claims of human-equivalent experience are prohibited.

Analysis owns analytical conclusions. Chart owns coordinate semantics. Presentation only renders results. Application orchestrates the use case. Detailed acceptance criteria live in `multi_timeframe_analysis_requirements.md`.

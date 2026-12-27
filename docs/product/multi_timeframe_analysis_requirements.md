# Multi-timeframe market-structure and trade-location requirements

## Analysis hierarchy

The analysis engine must support a configurable timeframe set and preserve each timeframe as an independent evidence context. The initial expected set is M1, M5, M15, M30, H1, H4, D1, W1, and MN1, subject to actual terminal availability and sufficient history.

- Higher timeframe: market regime, major swing structure, dominant supply/demand and major support/resistance.
- Middle timeframe: active trend legs, confirmed swing points, structure breaks, retests, and relevant zones.
- Lower timeframe: entry timing, rejection/acceptance, and precise invalidation only when higher-timeframe context is compatible.

Timeframe mapping is explicit; M5 is not assumed to be exactly one-third of M15 across session gaps. All bars are aligned by broker-server timestamps and known timezone semantics.

## Confirmed structure and anti-look-ahead

- A swing high/low requires explicit left- and right-side confirmation windows. It becomes confirmed only after all required right-side bars close.
- The forming candle is separate from the confirmed history and cannot confirm a swing, BOS, CHoCH, or breakout.
- A structure break requires a defined close-based or wick-based rule. The chosen rule is part of the evidence record.
- Distinguish a close beyond a level from a wick through a level that closes back inside (possible sweep/rejection).
- Once confirmed, a historical swing/structure event must not silently move or disappear. Any later invalidation is represented as a new event/state transition.
- Every analysis function must pass a future-data perturbation test: changing bars after decision time must not alter a decision that was already knowable at that time.

## Market structure and levels

The supported analysis vocabulary includes:
- HH, HL, LH, LL swing sequence and trend/range regime;
- internal and major structure, BOS and CHoCH;
- equal highs/lows and liquidity-pool candidates;
- liquidity sweep candidates with wick and close-back-inside evidence;
- support/resistance and supply/demand price zones;
- breakout, acceptance, retest, rejection, and invalidation;
- fair-value-gap/imbalance candidates under a versioned, explicit three-candle rule;
- previous day/week/month highs and lows, only when broker session boundaries are known;
- volatility context (for example, ATR) and volume/tick-volume context only when that field is present and its semantics are known.

Order blocks, institutional activity, liquidity intent, and market-maker behavior are interpretations, not directly observable facts. Each such label must state its algorithmic definition and limitations.

## Support/resistance zone strength

A zone has a lower and upper Decimal price bound, timeframe, creation/confirmation time, status, and supporting evidence. Strength is explainable and reproducible from independent tests/touches, rejection magnitude, recency, volatility-normalized distance, impulse away, and higher-timeframe confluence. Avoid double-counting one continuous interaction as multiple touches. Distinguish active, broken, retested, mitigated, and invalidated states. The output must identify the exact candles/events supporting each zone.

## Entry, stop, and target proposals

A proposal must include:
- direction and bounded entry area, not an unexplained single price;
- required trigger/confirmation and the evidence that satisfies it;
- structural invalidation and stop reference, including any volatility buffer;
- one or more targets tied to the next valid structural zones/levels;
- tick-size/digits rounding rules and quote-side assumptions;
- risk/reward assumptions and the exact source snapshot/timeframe set;
- explicit reasons to reject the setup.

No entry is proposed if the spread/quote side, instrument precision, target structure, or invalidation cannot be established from the connected terminal. These outputs are analysis only and must never place or modify orders.

## Confidence and abstention

Do not equate the number of indicators with independent evidence. Avoid arbitrary 0–100 confidence values. If a confidence score is introduced, it must be calibrated on out-of-sample data and report calibration method, sample size, error bars, and regime scope. Otherwise report evidence grades and unresolved conflicts.

Return no-signal/abstain for insufficient history, conflicting timeframes, low-quality/ambiguous swings, stale data, uncalibrated chart, unsupported instrument, or conditions outside the validated regime. Never manufacture a trade simply to fill an output field.

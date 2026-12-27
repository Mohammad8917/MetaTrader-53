# Adapted from QuantConnect Lean PivotPointsHighLow.cs.
# Copyright 2014 QuantConnect Corporation.
# Modified for this project: immutable Decimal-based streaming values;
# confirmation occurs only after the configured right-side bars arrive.
# Licensed under Apache-2.0; see licenses/Apache-2.0.txt.

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

PivotKind = Literal["high", "low"]


@dataclass(frozen=True, slots=True)
class OHLCBar:
    """Immutable OHLC values; timestamp is the bar-close time."""

    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    is_closed: bool

    def __post_init__(self) -> None:
        if not isinstance(self.is_closed, bool):
            raise TypeError("is_closed must be a boolean")
        if not isinstance(self.timestamp, datetime):
            raise TypeError("timestamp must be a datetime")
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware")
        for name in ("open", "high", "low", "close"):
            value = getattr(self, name)
            if not isinstance(value, Decimal):
                raise TypeError(f"{name} must be a Decimal")
            if not value.is_finite():
                raise ValueError(f"{name} must be finite")
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("OHLC values must satisfy low <= open/close <= high")


@dataclass(frozen=True, slots=True)
class ConfirmedPivot:
    kind: PivotKind
    timestamp: datetime
    price: Decimal
    confirmation_timestamp: datetime
    pivot_index: int
    confirmation_index: int

    def __post_init__(self) -> None:
        if self.kind not in ("high", "low"):
            raise ValueError("kind must be 'high' or 'low'")
        for name, value in (
            ("timestamp", self.timestamp),
            ("confirmation_timestamp", self.confirmation_timestamp),
        ):
            if not isinstance(value, datetime):
                raise TypeError(f"{name} must be a datetime")
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must be timezone-aware")
        if self.timestamp >= self.confirmation_timestamp:
            raise ValueError("pivot timestamp must precede confirmation timestamp")
        if not isinstance(self.price, Decimal) or not self.price.is_finite():
            raise ValueError("price must be a finite Decimal")
        if (
            not isinstance(self.pivot_index, int)
            or isinstance(self.pivot_index, bool)
            or self.pivot_index < 0
        ):
            raise ValueError("pivot_index must be a non-negative integer")
        if (
            not isinstance(self.confirmation_index, int)
            or isinstance(self.confirmation_index, bool)
            or self.confirmation_index <= self.pivot_index
        ):
            raise ValueError("confirmation_index must be an integer after pivot_index")


class ConfirmedPivotDetector:
    """Causal symmetric-window pivots; a candidate is emitted after right bars arrive."""

    __slots__ = ("_bars_seen", "_last_timestamp", "_radius", "_strict", "_window")

    def __init__(self, surrounding_bars: int, *, strict: bool = True) -> None:
        if (
            not isinstance(surrounding_bars, int)
            or isinstance(surrounding_bars, bool)
            or surrounding_bars < 1
        ):
            raise ValueError("surrounding_bars must be a positive integer")
        if not isinstance(strict, bool):
            raise TypeError("strict must be a boolean")
        self._radius = surrounding_bars
        self._strict = strict
        self._window: deque[tuple[int, OHLCBar]] = deque(maxlen=2 * surrounding_bars + 1)
        self._bars_seen = 0
        self._last_timestamp: datetime | None = None

    @property
    def bars_seen(self) -> int:
        return self._bars_seen

    @property
    def confirmation_lag(self) -> int:
        return self._radius

    def update(self, bar: OHLCBar) -> tuple[ConfirmedPivot, ...]:
        if not isinstance(bar, OHLCBar):
            raise TypeError("bar must be a validated OHLCBar")
        if not bar.is_closed:
            raise ValueError("only completed bars can confirm pivots")
        if self._last_timestamp is not None and bar.timestamp <= self._last_timestamp:
            raise ValueError("bar timestamps must be strictly increasing")

        index = self._bars_seen
        self._window.append((index, bar))
        self._bars_seen += 1
        self._last_timestamp = bar.timestamp
        if len(self._window) != self._window.maxlen:
            return ()

        window = tuple(self._window)
        pivot_index, pivot_bar = window[self._radius]
        others = tuple(item for idx, item in window if idx != pivot_index)
        if self._strict:
            is_high = all(item.high < pivot_bar.high for item in others)
            is_low = all(item.low > pivot_bar.low for item in others)
        else:
            is_high = all(item.high <= pivot_bar.high for item in others)
            is_low = all(item.low >= pivot_bar.low for item in others)

        found: list[ConfirmedPivot] = []
        if is_high:
            found.append(
                ConfirmedPivot(
                    "high", pivot_bar.timestamp, pivot_bar.high, bar.timestamp, pivot_index, index
                )
            )
        if is_low:
            found.append(
                ConfirmedPivot(
                    "low", pivot_bar.timestamp, pivot_bar.low, bar.timestamp, pivot_index, index
                )
            )
        return tuple(found)

    def reset(self) -> None:
        self._window.clear()
        self._bars_seen = 0
        self._last_timestamp = None

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Protocol

if TYPE_CHECKING:
    from datetime import datetime

DrawingTool = Literal[
    "crosshair",
    "horizontal_line",
    "vertical_line",
    "trend_line",
    "rectangle",
    "fibonacci_retracement",
]


def _require_integer(value: int, field: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{field} must be an integer")


@dataclass(frozen=True, slots=True)
class ScreenPoint:
    """Absolute physical-pixel point in Windows virtual-desktop coordinates."""

    x: int
    y: int

    def __post_init__(self) -> None:
        _require_integer(self.x, "x")
        _require_integer(self.y, "y")


@dataclass(frozen=True, slots=True)
class ScreenRect:
    """Physical-pixel rectangle in virtual-desktop space; origin may be negative."""

    left: int
    top: int
    width: int
    height: int

    def __post_init__(self) -> None:
        _require_integer(self.left, "left")
        _require_integer(self.top, "top")
        _require_integer(self.width, "width")
        _require_integer(self.height, "height")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Screen rectangle dimensions must be positive")


CaptureScope = Literal["workspace"]


@dataclass(frozen=True, slots=True)
class ChartCapture:
    """One-chart Workspace image; viewport is not plot-area bounds.

    ``captured_at`` is recorded immediately after MSS acquisition.
    """

    image_png: bytes
    captured_at: datetime
    symbol: str
    timeframe: str
    viewport: ScreenRect
    capture_scope: CaptureScope = "workspace"

    def __post_init__(self) -> None:
        if self.capture_scope != "workspace":
            raise ValueError("Current chart capture scope must be workspace")
        if not self.image_png:
            raise ValueError("Chart capture must contain image bytes")
        if not self.symbol.strip() or not self.timeframe.strip():
            raise ValueError("Chart capture must identify its symbol and timeframe")
        if self.captured_at.tzinfo is None or self.captured_at.utcoffset() is None:
            raise ValueError("Chart capture timestamp must be timezone-aware")


class ChartInteractionPort(Protocol):
    """Bounded human-style interaction with MT5; no trade execution."""

    def capture_chart(self) -> ChartCapture:
        """Capture a single-chart Workspace; the image is not guaranteed plot-only."""

    def focus_chart(self) -> None:
        """Focus the verified active chart."""

    def select_symbol(self, symbol: str) -> None:
        """Select an exact symbol already available in the connected terminal."""

    def select_timeframe(self, timeframe: str) -> None:
        """Select a supported timeframe using the chart UI."""

    def activate_drawing_tool(self, tool: DrawingTool) -> None:
        """Activate a chart drawing tool through the visible UI."""

    def click(self, point: ScreenPoint) -> None:
        """Perform one chart-region mouse click."""

    def drag(self, start: ScreenPoint, end: ScreenPoint) -> None:
        """Perform one chart-region mouse drag."""

    def cancel_current_action(self) -> None:
        """Cancel the current chart interaction without submitting an order."""

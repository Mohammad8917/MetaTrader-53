from datetime import UTC, datetime

import pytest

from metatrader.application.ports.chart_interaction import (
    ChartCapture,
    ScreenPoint,
    ScreenRect,
)


def test_screen_point_accepts_negative_virtual_desktop_coordinates() -> None:
    assert ScreenPoint(x=-1920, y=-40) == ScreenPoint(x=-1920, y=-40)


@pytest.mark.parametrize("value", [True, 1.5, "4"])
def test_screen_point_rejects_non_integer_coordinates(value: object) -> None:
    with pytest.raises(TypeError, match="integer"):
        ScreenPoint(x=value, y=0)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [False, 1.5, "4"])
def test_screen_rectangle_rejects_non_integer_geometry(value: object) -> None:
    with pytest.raises(TypeError, match="integer"):
        ScreenRect(left=0, top=0, width=value, height=10)  # type: ignore[arg-type]


def test_screen_rectangle_requires_positive_dimensions() -> None:
    with pytest.raises(ValueError, match="positive"):
        ScreenRect(left=0, top=0, width=0, height=500)


def test_chart_capture_requires_image_and_identity() -> None:
    with pytest.raises(ValueError, match="image bytes"):
        ChartCapture(
            image_png=b"",
            captured_at=datetime(2026, 12, 27, tzinfo=UTC),
            symbol="EURUSD",
            timeframe="H1",
            viewport=ScreenRect(left=0, top=0, width=100, height=100),
        )


def test_chart_capture_rejects_naive_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        ChartCapture(
            image_png=b"png",
            captured_at=datetime(2026, 12, 27),
            symbol="EURUSD",
            timeframe="H1",
            viewport=ScreenRect(left=0, top=0, width=100, height=100),
        )


def test_chart_capture_records_symbol_timeframe_and_viewport() -> None:
    capture = ChartCapture(
        image_png=b"png",
        captured_at=datetime(2026, 12, 27, tzinfo=UTC),
        symbol="EURUSD.a",
        timeframe="M15",
        viewport=ScreenRect(left=100, top=80, width=1200, height=700),
    )
    assert capture.symbol == "EURUSD.a"
    assert capture.timeframe == "M15"
    assert capture.viewport.width == 1200
    assert capture.capture_scope == "workspace"


def test_chart_capture_rejects_unsupported_capture_scope() -> None:
    with pytest.raises(ValueError, match="capture scope must be workspace"):
        ChartCapture(
            image_png=b"png",
            captured_at=datetime(2026, 12, 27, tzinfo=UTC),
            symbol="EURUSD",
            timeframe="H1",
            viewport=ScreenRect(left=0, top=0, width=100, height=100),
            capture_scope="plot_area",  # type: ignore[arg-type]
        )


def test_screen_point_accepts_valid_coordinates() -> None:
    assert ScreenPoint(x=0, y=0) == ScreenPoint(x=0, y=0)


def test_screen_rectangle_accepts_negative_virtual_desktop_origin() -> None:
    rectangle = ScreenRect(left=-1920, top=-80, width=100, height=100)
    assert rectangle.left == -1920
    assert rectangle.top == -80


@pytest.mark.parametrize(
    ("symbol", "timeframe"),
    [("", "H1"), ("EURUSD", "")],
)
def test_chart_capture_rejects_missing_symbol_or_timeframe(symbol: str, timeframe: str) -> None:
    with pytest.raises(ValueError, match="identify"):
        ChartCapture(
            image_png=b"png",
            captured_at=datetime(2026, 12, 27, tzinfo=UTC),
            symbol=symbol,
            timeframe=timeframe,
            viewport=ScreenRect(left=0, top=0, width=100, height=100),
        )

from datetime import UTC, datetime

import pytest

from metatrader.application.ports.chart_interaction import (
    ChartCapture,
    ScreenPoint,
    ScreenRect,
)


def test_screen_point_rejects_negative_coordinates() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        ScreenPoint(x=-1, y=20)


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


def test_screen_point_rejects_negative_y_coordinate() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        ScreenPoint(x=10, y=-1)


def test_screen_point_accepts_valid_coordinates() -> None:
    assert ScreenPoint(x=0, y=0) == ScreenPoint(x=0, y=0)


def test_screen_rectangle_rejects_negative_origin() -> None:
    with pytest.raises(ValueError, match="origin"):
        ScreenRect(left=10, top=-1, width=100, height=100)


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


@pytest.mark.parametrize(
    ("x", "y"),
    [
        (1.5, 0),
        (0, 2.5),
        (True, 0),
        (0, False),
        ("1", 0),
        (0, "2"),
        (None, 0),
        (0, None),
    ],
)
def test_screen_point_rejects_non_integer_coordinates(x: object, y: object) -> None:
    with pytest.raises(TypeError, match="must be an integer"):
        ScreenPoint(x=x, y=y)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("left", 1.5),
        ("left", True),
        ("left", "1"),
        ("left", None),
        ("top", 1.5),
        ("top", True),
        ("top", "1"),
        ("top", None),
        ("width", 1.5),
        ("width", True),
        ("width", "100"),
        ("width", None),
        ("height", 1.5),
        ("height", True),
        ("height", "100"),
        ("height", None),
    ],
)
def test_screen_rectangle_rejects_non_integer_fields(field: str, value: object) -> None:
    values: dict[str, int | object] = {
        "left": 0,
        "top": 0,
        "width": 100,
        "height": 100,
    }
    values[field] = value
    with pytest.raises(TypeError, match=f"{field} must be an integer"):
        ScreenRect(**values)  # type: ignore[arg-type]


def test_screen_rectangle_accepts_integer_geometry() -> None:
    assert ScreenRect(left=0, top=0, width=1, height=1) == ScreenRect(
        left=0, top=0, width=1, height=1
    )

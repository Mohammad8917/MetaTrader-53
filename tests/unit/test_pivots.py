from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from metatrader.domain.analysis.pivots import (
    ConfirmedPivot,
    ConfirmedPivotDetector,
    OHLCBar,
)

BASE = datetime(2026, 1, 1, tzinfo=UTC)


def bar(index: int, high: str, low: str) -> OHLCBar:
    return OHLCBar(
        BASE + timedelta(minutes=index),
        Decimal("10"),
        Decimal(high),
        Decimal(low),
        Decimal("10"),
        True,
    )


def test_pivot_is_not_emitted_until_right_side_bars_arrive() -> None:
    detector = ConfirmedPivotDetector(2)
    bars = [bar(0, "11", "9"), bar(1, "12", "8"), bar(2, "20", "10"), bar(3, "13", "8")]
    assert all(detector.update(item) == () for item in bars)
    result = detector.update(bar(4, "12", "9"))
    assert len(result) == 1
    assert (
        result[0].kind,
        result[0].price,
        result[0].pivot_index,
        result[0].confirmation_index,
    ) == ("high", Decimal("20"), 2, 4)
    assert result[0].timestamp == bars[2].timestamp
    assert result[0].confirmation_timestamp == BASE + timedelta(minutes=4)


def test_low_pivot_and_both_pivots() -> None:
    detector = ConfirmedPivotDetector(1)
    detector.update(bar(0, "12", "9"))
    detector.update(bar(1, "12", "2"))
    low = detector.update(bar(2, "11", "8"))
    assert [item.kind for item in low] == ["low"]
    detector.reset()
    detector.update(bar(0, "12", "8"))
    detector.update(bar(1, "20", "1"))
    both = detector.update(bar(2, "13", "7"))
    assert [item.kind for item in both] == ["high", "low"]


def test_non_pivot_window_and_confirmation_lag() -> None:
    detector = ConfirmedPivotDetector(1)
    assert detector.confirmation_lag == 1
    detector.update(bar(0, "10", "8"))
    detector.update(bar(1, "11", "7"))
    assert detector.update(bar(2, "12", "6")) == ()


def test_strict_and_relaxed_equal_high_and_low() -> None:
    strict_high, relaxed_high = ConfirmedPivotDetector(1), ConfirmedPivotDetector(1, strict=False)
    strict_low, relaxed_low = ConfirmedPivotDetector(1), ConfirmedPivotDetector(1, strict=False)
    high_results = []
    low_results = []
    for i, hi, lo in ((0, "12", "5"), (1, "15", "2"), (2, "15", "2")):
        high_results.append(
            (strict_high.update(bar(i, hi, "4")), relaxed_high.update(bar(i, hi, "4")))
        )
        low_results.append(
            (strict_low.update(bar(i, "16", lo)), relaxed_low.update(bar(i, "16", lo)))
        )
    assert not any(p.kind == "high" for p in high_results[-1][0])
    assert any(p.kind == "high" for p in high_results[-1][1])
    assert not any(p.kind == "low" for p in low_results[-1][0])
    assert any(p.kind == "low" for p in low_results[-1][1])


@pytest.mark.parametrize("radius", [0, -1, True, 1.5, "2"])
def test_radius_validation(radius: object) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        ConfirmedPivotDetector(radius)  # type: ignore[arg-type]


def test_strict_flag_validation() -> None:
    with pytest.raises(TypeError, match="boolean"):
        ConfirmedPivotDetector(1, strict=1)  # type: ignore[arg-type]


def test_bar_validation() -> None:
    with pytest.raises(TypeError, match="datetime"):
        OHLCBar(
            "bad", Decimal("1"), Decimal("2"), Decimal("0"), Decimal("1"), True
        )  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="timezone-aware"):
        OHLCBar(datetime(2026, 1, 1), Decimal("1"), Decimal("2"), Decimal("0"), Decimal("1"), True)
    with pytest.raises(TypeError, match="Decimal"):
        OHLCBar(BASE, 1, Decimal("2"), Decimal("0"), Decimal("1"), True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="finite"):
        OHLCBar(BASE, Decimal("1"), Decimal("NaN"), Decimal("0"), Decimal("1"), True)
    with pytest.raises(ValueError, match="low <= open/close <= high"):
        OHLCBar(BASE, Decimal("3"), Decimal("2"), Decimal("0"), Decimal("1"), True)


def test_invalid_or_non_monotonic_input_does_not_advance_detector() -> None:
    detector = ConfirmedPivotDetector(1)
    with pytest.raises(TypeError, match="validated OHLCBar"):
        detector.update(object())  # type: ignore[arg-type]
    first = bar(0, "12", "8")
    detector.update(first)
    with pytest.raises(ValueError, match="strictly increasing"):
        detector.update(first)
    assert detector.bars_seen == 1
    detector.reset()
    assert detector.bars_seen == 0
    detector.update(bar(0, "12", "8"))
    detector.update(bar(1, "20", "1"))
    assert len(detector.update(bar(2, "13", "7"))) == 2


def test_provisional_bar_cannot_confirm_a_pivot() -> None:
    detector = ConfirmedPivotDetector(1)
    provisional = OHLCBar(BASE, Decimal("10"), Decimal("12"), Decimal("8"), Decimal("10"), False)
    with pytest.raises(ValueError, match="completed bars"):
        detector.update(provisional)
    assert detector.bars_seen == 0


def test_bar_closed_flag_must_be_boolean() -> None:
    with pytest.raises(TypeError, match="is_closed"):
        OHLCBar(
            BASE, Decimal("10"), Decimal("12"), Decimal("8"), Decimal("10"), 1
        )  # type: ignore[arg-type]


def test_confirmed_pivot_rejects_invalid_kind_time_price_and_indices() -> None:
    valid = {
        "kind": "high",
        "timestamp": BASE,
        "price": Decimal("12"),
        "confirmation_timestamp": BASE + timedelta(minutes=1),
        "pivot_index": 0,
        "confirmation_index": 1,
    }
    with pytest.raises(ValueError, match="kind"):
        ConfirmedPivot(**(valid | {"kind": "side"}))  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="datetime"):
        ConfirmedPivot(**(valid | {"timestamp": "bad"}))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="timezone-aware"):
        ConfirmedPivot(**(valid | {"timestamp": datetime(2026, 1, 1)}))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="precede"):
        ConfirmedPivot(**(valid | {"confirmation_timestamp": BASE}))
    with pytest.raises(ValueError, match="finite Decimal"):
        ConfirmedPivot(**(valid | {"price": Decimal("NaN")}))
    with pytest.raises(ValueError, match="non-negative integer"):
        ConfirmedPivot(**(valid | {"pivot_index": True}))
    with pytest.raises(ValueError, match="after pivot_index"):
        ConfirmedPivot(**(valid | {"confirmation_index": 0}))


def test_confirmed_pivot_rejects_non_decimal_and_boolean_confirmation_index() -> None:
    valid = {
        "kind": "high",
        "timestamp": BASE,
        "price": Decimal("12"),
        "confirmation_timestamp": BASE + timedelta(minutes=1),
        "pivot_index": 0,
        "confirmation_index": 1,
    }
    with pytest.raises(ValueError, match="finite Decimal"):
        ConfirmedPivot(**(valid | {"price": 12}))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="after pivot_index"):
        ConfirmedPivot(**(valid | {"confirmation_index": True}))



def test_confirmed_pivot_event_is_not_rewritten_by_later_bars() -> None:
    detector = ConfirmedPivotDetector(1, 1)
    detector.update(bar(0, "8", "7"))
    detector.update(bar(1, "20", "6"))
    first = detector.update(bar(2, "10", "8"))
    assert len(first) == 1
    confirmed = first[0]
    detector.update(bar(3, "9", "9"))
    detector.update(bar(4, "8", "10"))
    assert confirmed == first[0]
    assert (confirmed.pivot_index, confirmed.confirmation_index) == (1, 2)



def test_candidate_must_dominate_both_preceding_and_following_bars() -> None:
    cases = (
        (
            "high",
            (bar(0, "21", "8"), bar(1, "20", "7"), bar(2, "10", "9")),
        ),
        (
            "high",
            (bar(0, "10", "8"), bar(1, "20", "7"), bar(2, "21", "9")),
        ),
        (
            "low",
            (bar(0, "12", "0"), bar(1, "13", "1"), bar(2, "11", "5")),
        ),
        (
            "low",
            (bar(0, "12", "5"), bar(1, "13", "1"), bar(2, "11", "0")),
        ),
    )
    for kind, bars in cases:
        detector = ConfirmedPivotDetector(1)
        events = tuple(event for item in bars for event in detector.update(item))
        assert not any(event.kind == kind and event.pivot_index == 1 for event in events)

"""Revenue target analysis uses major currency units and percentage points."""

from decimal import Decimal

import pytest

from dashboard.processing import sales


def test_revenue_below_target():
    result = sales.analyze_revenue_target(119_600, 150_000)

    assert float(result.achievement_percent) == pytest.approx(79.73, abs=0.005)
    assert result.remaining == 30_400


def test_revenue_above_target():
    result = sales.analyze_revenue_target(120_000, 100_000)

    assert result.achievement_percent == 120
    assert result.remaining == 0
    assert result.exceeded_by == 20_000


def test_zero_revenue():
    result = sales.analyze_revenue_target(0, 100_000)

    assert result.achievement_percent == 0
    assert result.remaining == 100_000


@pytest.mark.parametrize("target", [0, -1], ids=["zero", "negative"])
def test_reject_nonpositive_target(target):
    with pytest.raises(ValueError):
        sales.analyze_revenue_target(119_600, target)


@pytest.mark.parametrize(
    "actual, status, remaining, exceeded",
    [
        ("999.99", "below_target", "0.01", "0"),
        ("1000.00", "achieved", "0", "0"),
        ("1000.01", "exceeded", "0", "0.01"),
    ],
)
def test_status_uses_exact_amounts(actual, status, remaining, exceeded):
    result = sales.analyze_revenue_target(Decimal(actual), 1000)
    assert result.status == status
    assert result.remaining == Decimal(remaining)
    assert result.exceeded_by == Decimal(exceeded)
    assert round(result.achievement_percent, 2) == 100


@pytest.mark.parametrize("target", [None, True, "invalid", float("nan"), Decimal("Infinity")])
def test_reject_invalid_target(target):
    with pytest.raises(ValueError, match="target"):
        sales.analyze_revenue_target(100, target)

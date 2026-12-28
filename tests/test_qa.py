"""Independent regression cases for the retail CSV workflow."""
from datetime import date
from pathlib import Path

import pytest

from dashboard.processing import sales
from dashboard.validation.sales import load_sales, validate_sales

FIRST = date(2026, 12, 1)
LAST = date(2026, 12, 2)


@pytest.fixture
def lines():
    return sales.calculate_revenue(load_sales("data/sales.csv"))


def test_revenue(lines):
    assert sales.total_revenue(lines) == 119600


def test_units(lines):
    assert sales.total_units_sold(lines) == 18


def test_transactions(lines):
    assert sales.transaction_count(lines) == 4


def test_leader(lines):
    totals = sales.revenue_by_product(lines)
    assert sales.top_products(totals) == ["Monitor"]
    assert totals["Monitor"] == 90000


@pytest.mark.parametrize("file,reason", [
    ("missing_columns", "Missing required columns: Unit Price"),
    ("negative_quantities", "Record 3, Quantity: enter a positive whole number"),
    ("invalid_dates", "Record 4, Date: invalid calendar date"),
])
def test_invalid_csv(file, reason):
    with pytest.raises(ValueError, match=reason):
        load_sales(Path("tests/fixtures") / f"{file}.csv")


@pytest.mark.parametrize("content,reason", [
    (b"", "column names"),
    (b"Date,Product,Quantity,Unit Price\n", "at least one sales record"),
])
def test_empty_csv(content, reason):
    with pytest.raises(ValueError, match=reason):
        validate_sales(content)


@pytest.mark.parametrize("products,start,end,indices,total", [
    (["Keyboard"], FIRST, LAST, [0, 3], 20000),
    ([], FIRST, FIRST, [0, 1], 22100),
    ([], LAST, LAST, [2, 3], 97500),
    (["Keyboard", "Mouse"], LAST, LAST, [3], 7500),
    (["Monitor"], FIRST, FIRST, [], 0),
])
def test_filters(lines, products, start, end, indices, total):
    result = sales.filter_sales(lines, products, start, end)
    assert result.index.tolist() == indices
    assert sales.total_revenue(result) == total
    assert sales.transaction_count(result) == len(indices)
    if not indices:
        assert sales.total_units_sold(result) == 0
        assert sales.top_products(sales.revenue_by_product(result)) == []
        assert sales.daily_revenue(result) == {}


def test_retail_download_can_be_reopened(lines):
    selection = sales.filter_sales(lines, ["Keyboard"], FIRST, LAST)
    downloaded = sales.export_csv(sales.records(selection))
    reopened = sales.calculate_revenue(validate_sales(downloaded))
    assert sales.total_revenue(reopened) == 20000
    assert sales.transaction_count(reopened) == 2

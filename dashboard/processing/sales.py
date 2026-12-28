"""Sales calculations for validated rows. Public monetary results use major units."""

from decimal import Decimal

import pandas as pd


def _amount(minor: int) -> Decimal:
    whole, fraction = divmod(minor, 100)
    return Decimal(f"{whole}.{fraction:02d}")


def calculate_revenue(sales: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with each line's revenue in minor currency units."""
    return sales.assign(revenue_minor=sales["quantity"] * sales["unit_price_minor"])


def total_revenue(lines):
    return _amount(sum(lines["revenue_minor"]))


def total_units_sold(lines):
    return sum(lines["quantity"])


def transaction_count(lines):
    # Without receipt IDs each input line represents one transaction.
    if "transaction_id" in lines:
        return lines["transaction_id"].nunique()
    return len(lines)


def _group_revenue(lines, column):
    groups = lines.groupby(column, sort=True)["revenue_minor"]
    return {key: _amount(sum(values)) for key, values in groups}


def revenue_by_product(lines):
    totals = _group_revenue(lines, "product")
    # Stable sorting preserves alphabetical order for ties.
    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


def daily_revenue(lines):
    return _group_revenue(lines, "date")


def top_products(product_totals):
    """Return all leaders in alphabetical order, including zero-price ties."""
    highest = max(product_totals.values(), default=None)
    return sorted(name for name, value in product_totals.items() if value == highest)


def filter_sales(lines, products, start, end):
    """Keep source order and include both boundary dates."""
    mask = lines.date.between(start, end)
    if products:
        mask &= lines["product"].isin(products)
    return lines.loc[mask]


def records(lines):
    """Project the normalized rows into a table without internal paise fields."""
    fields = ["date", "product", "quantity"]
    if "transaction_id" in lines:
        fields.insert(0, "transaction_id")
    table = lines[fields].copy()
    for field in ("unit_price", "revenue"):
        table[field] = lines[field + "_minor"].map(lambda value: str(_amount(value)))
    return table


def export_csv(table):
    """Protect spreadsheet users from formulas in uploaded text fields."""
    safe = table.copy()
    for field in ("transaction_id", "product"):
        if field in safe:
            safe[field] = safe[field].map(
                lambda text: "'" + text if text.startswith(("=", "+", "-", "@")) else text
            )
    # Preserve the retail input format so downloads can be uploaded again.
    if "transaction_id" not in safe:
        safe = safe.rename(columns={
            "date": "Date", "product": "Product", "quantity": "Quantity",
            "unit_price": "Unit Price", "revenue": "Revenue",
        })
    return safe.to_csv(index=False).encode("utf-8")

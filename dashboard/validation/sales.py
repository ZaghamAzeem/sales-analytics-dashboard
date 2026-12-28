"""Read and validate a complete sales CSV before returning any rows."""

import csv
from datetime import date
from io import StringIO
from pathlib import Path
import re

import pandas as pd

MAX_BYTES = 10 * 1024 * 1024
RETAIL = {"Date": "date", "Product": "product", "Quantity": "quantity", "Unit Price": "unit_price"}


def _columns(header):
    names = [name.strip() for name in header]
    if not names or "" in names or len(names) != len(set(names)):
        raise ValueError("Provide unique, nonempty column names.")
    # The retail export has no receipt ID. The receipt format requires it.
    receipt = ["transaction_id", *RETAIL.values()]
    required = list(RETAIL)
    if set(receipt).issubset(names) or set(RETAIL).isdisjoint(names):
        required = receipt
    missing = [name for name in required if name not in names]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    if "transaction_id" in names and "transaction_id" not in required:
        required.append("transaction_id")
    return {name: names.index(name) for name in required}


def _parse(field, value):
    if not value:
        raise ValueError("missing value")
    if field == "date":
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("use YYYY-MM-DD")
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise ValueError("invalid calendar date") from None
    if field == "quantity":
        if not re.fullmatch(r"[0-9]+", value) or int(value) == 0:
            raise ValueError("enter a positive whole number")
        return int(value)
    if field == "unit_price":
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", value):
            raise ValueError("enter a nonnegative price with at most two decimals")
        # Store paise as integers so multiplication and addition stay exact.
        whole, _, fraction = value.partition(".")
        return int(whole) * 100 + int(fraction.ljust(2, "0"))
    return value


def validate_sales(content: bytes) -> pd.DataFrame:
    """Validate UTF-8 CSV bytes, preserving product names and receipt IDs as text."""
    if len(content) > MAX_BYTES:
        raise ValueError("CSV exceeds 10 MiB.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("Save the CSV as UTF-8.") from None

    reader = csv.reader(StringIO(text, newline=""), strict=True)
    try:
        return _validate_rows(reader)
    except csv.Error as error:
        raise ValueError(f"Malformed CSV near line {reader.line_num}: {error}") from None


def _validate_rows(reader):
    header = next(reader, [])
    columns = _columns(header)
    records = []
    receipt_dates = {}
    errors = []
    count = 0
    for number, row in enumerate(reader, start=2):
        if len(row) != len(header):
            raise ValueError(f"Record {number}: expected {len(header)} fields.")
        record = {}
        for name, position in columns.items():
            field = RETAIL.get(name, name)
            try:
                record[field] = _parse(field, row[position].strip())
            except ValueError as error:
                count += 1
                if len(errors) < 20:
                    errors.append(f"Record {number}, {name}: {error}")
        if len(record) != len(columns):
            continue
        if "transaction_id" in record:
            first = receipt_dates.setdefault(record["transaction_id"], record["date"])
            if first != record["date"]:
                raise ValueError(f"Record {number}: transaction_id has inconsistent dates.")
        records.append(record)

    if count:
        raise ValueError(f"{count} invalid fields:\n" + "\n".join(errors))
    if not records:
        raise ValueError("Provide at least one sales record.")
    # Keep Python integers so large totals cannot overflow a fixed-width dtype.
    return pd.DataFrame(records, dtype=object).rename(columns={"unit_price": "unit_price_minor"})


def load_sales(path) -> pd.DataFrame:
    """Read a local file with the same size limit as an upload."""
    with Path(path).open("rb") as source:
        return validate_sales(source.read(MAX_BYTES + 1))

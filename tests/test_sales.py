import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from dashboard.processing import sales
from dashboard.validation.sales import MAX_BYTES, load_sales, validate_sales

HEADER = b"Date,Product,Quantity,Unit Price\n"


class ValidationTests(unittest.TestCase):
    def test_exact_csv_byte_limit(self):
        header = b"Date,Product,Quantity,Unit Price,Extra\n"
        row = b"2026-01-01,Tea,2,3.00,"
        prefix = header + (row + b"x" * 100000 + b"\n") * 104 + row
        content = prefix.ljust(10 * 1024 * 1024, b"x")
        self.assertEqual(len(validate_sales(content)), 105)
        with self.assertRaisesRegex(ValueError, "exceeds 10 MiB"):
            validate_sales(content + b"x")

    def test_fixtures(self):
        for fixture, message in [
            ("missing_columns", "Missing required columns: Unit Price"),
            ("missing_values", "2 invalid fields"),
            ("negative_quantities", "Quantity"),
            ("invalid_dates", "invalid calendar date"),
        ]:
            with self.subTest(fixture=fixture), self.assertRaisesRegex(ValueError, message):
                load_sales(Path("tests/fixtures") / f"{fixture}.csv")

    def test_invalid_fields(self):
        for row, field in [
            ("2026-12-01,A,1,-1", "Unit Price"),
            ("2026-12-01,A,1,0.001", "Unit Price"),
            ("2026-12-01,A,0,1", "Quantity"),
            ("2026-12-01,A,1.5,1", "Quantity"),
            ("2026-12-01,  ,1,1", "Product"),
            ("01/12/2026,A,1,1", "Date"),
        ]:
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "Record 2, " + field):
                validate_sales(HEADER + row.encode())

    def test_bad_files(self):
        for content in [b"", HEADER, b"\xff", HEADER + b'x,"oops', HEADER + b"x,y",
                        b"Date,Product,Quantity,Unit Price,Date", b"x" * (MAX_BYTES + 1)]:
            with self.subTest(size=len(content)), self.assertRaises(ValueError):
                validate_sales(content)

    def test_extra_column_and_reordered_headers(self):
        content = b"product,date,quantity,unit_price,transaction_id,Date\nA,2026-01-01,1,2,001,unused"
        self.assertEqual(validate_sales(content).transaction_id.tolist(), ["001"])

    def test_receipt_date_conflict(self):
        content = b"transaction_id,date,product,quantity,unit_price\n01,2026-01-01,A,1,1\n01,2026-01-02,B,1,1"
        with self.assertRaisesRegex(ValueError, "inconsistent dates"):
            validate_sales(content)


class ProcessingTests(unittest.TestCase):
    def test_retail(self):
        lines = sales.calculate_revenue(load_sales("data/sales.csv"))
        self.assertEqual(lines.revenue_minor.tolist(), [1250000, 960000, 9000000, 750000])
        self.assertEqual(sales.total_revenue(lines), 119600)
        self.assertEqual(sales.total_units_sold(lines), 18)
        self.assertEqual(sales.transaction_count(lines), 4)
        totals = sales.revenue_by_product(lines)
        self.assertEqual(totals, {"Monitor": 90000, "Keyboard": 20000, "Mouse": 9600})
        self.assertEqual(sales.top_products(totals), ["Monitor"])
        self.assertEqual(sales.daily_revenue(lines), {
            date(2026, 12, 1): 22100, date(2026, 12, 2): 97500,
        })

    def test_receipts_and_exact_prices(self):
        lines = sales.calculate_revenue(load_sales("data/samples/sales.csv"))
        self.assertEqual(lines.transaction_id.iloc[0], "003")
        self.assertEqual(sales.transaction_count(lines), 4)
        self.assertEqual(sales.total_revenue(lines), Decimal("25.80"))
        self.assertEqual(list(sales.daily_revenue(lines).values()), [11, 12, Decimal("2.80")])

    def test_ties_and_empty_selection(self):
        lines = sales.calculate_revenue(validate_sales(
            HEADER + b"2024-02-29,Z,1,0\n2024-02-29,NA,1,0"))
        self.assertEqual(sales.top_products(sales.revenue_by_product(lines)), ["NA", "Z"])
        self.assertEqual(sales.top_products(sales.revenue_by_product(lines.iloc[:0])), [])

    def test_filtered_export(self):
        lines = sales.calculate_revenue(load_sales("data/samples/sales.csv"))
        rows = sales.filter_sales(lines, ["Tea", "Juice"], date(2026, 1, 2), date(2026, 1, 3))
        table = sales.records(rows)
        table.loc[0, "product"] = "=Tea,Black"
        self.assertEqual(sales.export_csv(table).decode().splitlines(), [
            "transaction_id,date,product,quantity,unit_price,revenue",
            "003,2026-01-03,\"'=Tea,Black\",1,2.50,2.50",
            "004,2026-01-03,Juice,3,0.10,0.30",
        ])

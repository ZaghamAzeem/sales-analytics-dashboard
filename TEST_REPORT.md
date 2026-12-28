# Sales Analytics Dashboard QA report

**Final result — 27 passed, 0 failed, 0 skipped.** Python 3.12, pytest 8.4.2.
The initial run of tests/test_qa.py had 14 passes and one failure.
The final run includes those 15 cases and 12 existing unittest cases.
Running unittest separately confirmed the same 12 cases. Dependency checks passed.

## New pytest cases

The input is data/sales.csv unless a fixture or alternate input is specified.
Dates in the filter cases refer to December 2026. Row positions are one-based, excluding the header.

| Case | Expected | Observed after fixes | Status |
|---|---|---|---|
| Total revenue | PKR 119,600 | PKR 119,600 | Pass |
| Units | 18 | 18 | Pass |
| Transactions | 4 | 4 rows counted | Pass |
| Revenue leader | Monitor at PKR 90,000 | Monitor at PKR 90,000 | Pass |
| Missing column | Reject and name Unit Price | ValueError naming Unit Price | Pass |
| Negative quantity | Reject record 3 | Record 3 required a positive whole number | Pass |
| Invalid date | Reject February 30 | Record 4 reported invalid calendar date | Pass |
| Zero-byte input | Reject missing headers | ValueError requesting column names | Pass |
| Header only | Require a sales row | ValueError requesting at least one record | Pass |
| Keyboard, both days | Rows 1 and 4, PKR 20,000 | Rows 1 and 4, PKR 20,000 | Pass |
| December 1 only | Rows 1 and 2, PKR 22,100 | Rows 1 and 2, PKR 22,100 | Pass |
| December 2 only | Rows 3 and 4, PKR 97,500 | Rows 3 and 4, PKR 97,500 | Pass |
| Keyboard and Mouse, December 2 | Row 4, PKR 7,500 | Row 4, PKR 7,500 | Pass |
| Monitor, December 1 | No rows, zero totals, no leader or daily points | Empty selection, all totals zero, no leader or daily points | Pass |
| Reopen Keyboard export | Two transactions, PKR 20,000 | Two transactions, PKR 20,000 | Pass |

## Graphical review

Used Playwright with desktop Chromium against a running Streamlit instance. Visually inspected the rendered sample screen.

| Case | Expected | Observed | Status |
|---|---|---|---|
| Load sample | Four cards, two readable charts and four rows | Correct cards, both charts 502 pixels wide, four visible rows | Pass |
| Filter and download | Only Keyboard sales | Two Keyboard rows with revenues 12,500 and 7,500 | Pass |
| Reset | Restore full revenue | PKR 119,600 | Pass |
| Company setting | Update heading | Demo Store appeared | Pass |
| Negative quantity upload | Explain rejection | Correction message appeared | Pass |
| Valid receipt upload and date filter | 25.80 overall and 11.00 on January 1 | PKR 25.80 then PKR 11.00 | Pass |
| Currency setting | Label only | USD 11.00 with unchanged amount | Pass |
| Upload actual downloaded CSV | Restore Keyboard total | USD 20,000 with USD label selected | Pass |
| Reload sample under USD | Disclose source currency and no conversion | Explicit PKR and USD explanation displayed | Pass |

## Defects fixed

1. The retail download used lowercase receipt headers without a transaction ID. Reopening it failed with a missing transaction_id error. Retail exports now retain the four original headers plus Revenue. Receipt exports retain their existing schema. Both pytest and Chromium verified the retail round trip.
2. The sample caption displayed PKR alongside a different selected currency without explaining the discrepancy. The dashboard now explains that changing the label leaves the amount unchanged. Chromium confirmed this with USD.

## Remaining limitations

- The run emitted 16 Matplotlib warnings about deprecated NumPy timedelta behavior. Review compatibility before upgrading these libraries.
- Browser checks covered desktop Chromium only. Mobile layouts, other browsers, accessibility and concurrent load remain unverified.
- Without receipt IDs, each row counts as a transaction. Currency settings do not perform exchange-rate conversion.
- The browser walkthrough was separate from the pytest suite.

## Reproduce the automated checks

From the project root with the Python virtual environment active, run

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m pip check
```

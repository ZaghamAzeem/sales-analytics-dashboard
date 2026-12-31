# Sales Analytics Dashboard requirements

A retail analyst should be able to answer “What sold, when, and for how much?” from a single sales export without writing code.

## CSV contract

One row represents one product line on a receipt. Accept one UTF-8 comma-separated CSV with a header and at least one data row. For receipt files, require these case-sensitive headers exactly once, in any order. Ignore extra columns and disclose their exclusion from downloads.

| Field | Rule |
|---|---|
| transaction_id | Nonempty text unique to a receipt across the file. Preserve leading zeros. All lines with the same ID must share a date. |
| date | Valid calendar date in YYYY-MM-DD format, using the store’s business date. |
| product | Nonempty product name. Match case exactly after trimming surrounding whitespace. |
| quantity | Positive whole number of units. |
| unit_price | Nonnegative decimal with up to two fractional digits, a decimal point if needed, and no currency symbols or grouping separators. |

The data modules also accept the retail headers `Date,Product,Quantity,Unit Price`. Without a transaction_id, count each row as a separate transaction.

Trim surrounding whitespace. Count repeated lines as supplied because a receipt can contain identical items. Assume one currency per file and display amounts to two decimal places without assuming a currency symbol. The supplied price reflects any discounts. Returns, separate tax calculations and currency conversion are outside this release.

## Functional requirements

| ID | User-visible behavior |
|---|---|
| R01 | Show the required format before upload. Accept one CSV up to 10 MiB. Replacing or clearing it resets filters and results. |
| R02 | Reject malformed, empty, oversized or invalid files as a whole. Explain how to correct errors, including record and field where possible. Allow retry. |
| R03 | Sum line revenue, calculated as quantity multiplied by unit price. |
| R04 | Sum quantity across matching lines. |
| R05 | Count distinct transaction IDs with at least one matching line. Without IDs, count matching rows. |
| R06 | Rank products by summed revenue. Show the leader and its revenue. List all tied leaders alphabetically. |
| R07 | Plot daily revenue in chronological order, with markers for observed dates. Leave gaps for missing dates because coverage is unknown. |
| R08 | Show revenue by product in descending horizontal bars, breaking ties alphabetically. |
| R09 | Combine a product multiselect with an inclusive date range. Empty product selection means all products. Default to the entire file and offer reset. |
| R10 | Download matching lines in source order as filtered_sales.csv with the applicable four retail or five receipt fields and a final revenue column. |

All metrics, charts and downloads use the same matching lines. Block incomplete or reversed ranges with guidance. For no matches, show zero totals, no leader and a clear message. Hide charts and disable download.

## Operating constraints

Use Python, Streamlit, Pandas and Matplotlib. Run locally without Codex, an AWS account, a database or external APIs. Keep sales data in session memory only. Support later Docker packaging and AWS hosting. Deployment and user accounts are separate work.

## Optional settings persistence

Allow explicit Save settings and Load saved settings through FastAPI for one shared training profile. Protect existing entries with confirmation. Limit persistence to company, display currency, optional positive decimal target and server timestamp. Keep standalone operation and session data available during failures.

## Lecture 8 history

Retain one settings-only snapshot per committed save. Expose bounded read-only history through FastAPI and an explicit Streamlit refresh. Schema changes require a separate maintenance process. No sales or customer records may enter settings or history.

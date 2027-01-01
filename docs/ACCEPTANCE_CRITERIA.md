# Sales Analytics Dashboard acceptance criteria

Proposed release checks. These are expected outcomes for future implementation.

## Reference CSV

Use this [deliberately unsorted file](../data/samples/sales.csv) to test receipt counting, exact prices and chart ordering.

```csv
transaction_id,date,product,quantity,unit_price
003,2026-01-03,Tea,1,2.50
001,2026-01-01,Tea,2,2.50
001,2026-01-01,Coffee,1,6.00
002,2026-01-02,Coffee,2,6.00
004,2026-01-03,Juice,3,0.10
```

## Expected dashboard results

Dates below refer to January 2026. Each row starts from reset filters.

| Selection | Revenue | Units | Transactions | Top product and revenue |
|---|---:|---:|---:|---|
| All | 25.80 | 9 | 4 | Coffee 18.00 |
| January 1 only | 11.00 | 3 | 1 | Coffee 6.00 |
| Tea only | 7.50 | 3 | 2 | Tea 7.50 |
| Tea and Juice, January 2–3 | 2.80 | 4 | 2 | Tea 2.50 |
| Coffee, January 3 | 0.00 | 0 | 0 | None |

## Functional checks

- **R01–R02** — The initial screen explains the schema. Uploading the reference CSV succeeds. Test empty, header-only, invalid UTF-8, malformed quoting, wrong field count, duplicate or missing headers and files over 10 MiB individually. Each blocks analysis and explains the issue. A valid file exactly at the limit passes.
- **R02** — Independently try a blank product or ID, February 30, the same receipt on two dates, zero or fractional quantity, negative price and three decimal places. Each error identifies the affected record and field. No previous results remain available. A corrected upload succeeds.
- **R03–R06** — Verify every table row. Change the first Tea line’s price to 13.00 to produce a tie. Coffee and Tea both appear at 18.00 each. A separate zero-price sale increases units and receipt count without increasing revenue.
- **R07** — The labeled daily chart shows 11.00, 12.00 and 2.80 in date order. Tea alone shows two disconnected markers on January 1 and 3. A one-day selection remains visible.
- **R08** — The labeled product chart shows Coffee 18.00, Tea 7.50 and Juice 0.30 in that order. With 21 products, all are reachable across two pages. Each chart’s full set of values sums to the displayed revenue.
- **R09** — Check both date boundaries, combined filters and reset against the table. Incomplete or reversed ranges cannot produce results. No matches show a message, no charts and a disabled download. Clearing the upload removes results.
- **R10** — For Tea and Juice on January 2–3, filtered_sales.csv contains the five required headers plus revenue, then only IDs 003 and 004 in order with revenues 2.50 and 0.30. Verify leading zeros in a text editor. A quoted product containing a comma remains one field. Formula-like product names receive a protective apostrophe. Extra input columns and row indexes are absent.

## Operational checks

Install documented dependencies in a clean Python 3.12 environment. Start from the project root without Codex, AWS credentials or external network access after installation. Verify the health endpoint and complete the upload-to-download workflow. Open a second independent browser session and confirm it starts empty. Restart the server and confirm no previous sales data is restored. Check that the application wrote no sales records to disk or logs.

## Shared settings

Save a fictional profile, open a new session and verify defaults until Load saved settings is clicked. Verify the company, currency and target restore without restoring any sales rows. Check replacement requires confirmation and invalid inputs leave the profile unchanged. Stop the database and verify both actions report failure while the report remains usable. In standalone mode verify both buttons are disabled.

## Lecture 8

Verify fresh and repeated migrations, empty and populated Lecture 7 adoption, schema drift refusal and exact timestamp preservation. Force a failed history insert during creation and replacement. Neither operation may leave a partial change. Check bounded pooling, recovery, read-only history, restricted permissions and a separate database restore. History refresh must preserve drafts during an outage.

## Lecture 10

Run the HTTP regression suite first. In the same project enable HTTPS and
verify both SANs with explicit CA trust, reject unrelated identities and
untrusted chains, negotiate TLS 1.2 and 1.3 and require protocol alerts for
older clients. Check redirect authority, port, encoded path and query.
Exercise WSS and CSV transfer in an isolated browser. Verify replacement,
failed activation recovery and explicit rollback before returning to HTTP.
The dashboard, API and database container IDs must stay unchanged across
mode switches. No CA key may enter a container or image.

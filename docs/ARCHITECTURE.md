# Sales Analytics Dashboard architecture

Approved design for the [requirements](REQUIREMENTS.md).

## Standalone and Compose operation

Streamlit serves the interface and handles browser interactions. Standalone mode calls `dashboard.processing.sales.analyze_revenue_target` directly.
In Compose, `dashboard/target_client.py` posts only decimal strings for `actual`
and `target` to `$SALES_API_URL/revenue-target`. FastAPI calls the same function.
The client uses a three-second socket timeout and validates response size,
media type, decimal fields and status. A failed request triggers a visible
local fallback for that rerun. Uploads and filtering stay in Streamlit.

    CSV upload → validation → session DataFrame → product and date filters
                                                      ↓
                                               matching lines
                                                ├─ metrics
                                                ├─ grouped revenue → Matplotlib
                                                └─ CSV download

| Path | Responsibility |
|---|---|
| app.py | Launch the Streamlit interface. |
| dashboard/ui/ | Render upload, feedback and future filters, metrics, figures and downloads. |
| dashboard/validation/ | Check CSV structure, field values and cross-record consistency. |
| dashboard/processing/ | Normalize validated records, filter rows, aggregate values and serialize exports. |

## Data flow and correctness

1. Clear prior results on upload change. Check size before parsing. Read fields as strings, preserving IDs such as 001 and names such as NA. Check raw headers and record widths before Pandas can rename duplicate headers or infer types. Limit displayed errors to the first 20 with a total count.
2. Convert validated prices from decimal strings to integer minor units. Use Python integers for exact multiplication and totals, avoiding fixed-width overflow. Format amounts at display and export boundaries. Convert to plotting values only for charts.
3. Keep the validated DataFrame in Streamlit session state. Reuse it across filter changes without caching uploads globally. Apply a single combined mask before aggregation. A two-product receipt contributes only the selected lines to revenue and counts once if any line matches.
4. Group by date and by product once per selection. Derive the leader from the product totals. Split the daily line at calendar gaps. Paginate long product rankings in groups of 20 without changing metrics or downloads. Use independent headless figures and release them after rendering.
5. Generate UTF-8 CSV in memory with correctly quoted fields and no DataFrame index. Prefix formula-like text beginning with =, +, - or @ with an apostrophe for spreadsheet safety. Disclose this transformation in the download help.

## Runtime and deployment boundary

Target Python 3.12 with tested dependency versions in requirements.txt. The planned launch command from the project root is `python -m streamlit run app.py`. Use relative paths, disable usage telemetry and avoid logging raw sales records. A session reset or server restart requires re-upload.

For future Docker deployment, run as a non-root user, bind to 0.0.0.0 inside the container and configure the port externally (default 8501). Probe /_stcore/health. An AWS ECS Fargate service behind an HTTPS Application Load Balancer is one option. Protect access before exposing sales data, support WebSockets and use session affinity for multiple replicas. Measure peak memory with concurrent uploads before selecting task size. The upload cap limits input bytes, not total memory use.

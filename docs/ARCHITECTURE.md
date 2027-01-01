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

For standalone Docker operation, run as a non-root user, bind to 0.0.0.0 inside the container and configure the port externally (default 8501). Probe /_stcore/health. An AWS ECS Fargate service behind an HTTPS Application Load Balancer is one option. Protect access before exposing sales data, support WebSockets and use session affinity for multiple replicas. Measure peak memory with concurrent uploads before selecting task size. The upload cap limits input bytes, not total memory use.

## PostgreSQL foundation

See [PostgreSQL setup](POSTGRESQL_GUIDE.md). FastAPI uses Psycopg 3 in synchronous handlers for GET and PUT `/settings` and GET `/ready/db`. Database connections are opened on demand. Streamlit button callbacks call `dashboard/settings_client.py` over HTTP using `SALES_API_URL`. Only FastAPI accesses PostgreSQL. A conditional PUT with `If-None-Match: *` uses ON CONFLICT DO NOTHING and returns 412 if a profile exists. A second explicit click with the same draft authorizes an unconditional replacement. Concurrent confirmed updates follow last-write-wins semantics. The client checks the returned fields and timestamp before reporting success. Load validates the full response before updating the three widget keys. Neither operation serializes session state or sales records.

## CI service boundaries

Docker CI keeps one required job, `test`. It exercises standalone Streamlit, then Streamlit and FastAPI without PostgreSQL, then the complete stack. The database is reachable from FastAPI as `db:5432` on the internal network. Only Nginx publishes a loopback port. A database outage must leave the revenue endpoint usable while settings operations report failure.

The test project is `dashboard-ci-<run ID>-<attempt>`. Its named volume survives the intermediate Compose teardown. CI compares the profile and timestamp after container replacement, then verifies ownership before final volume deletion. See the [database test sequence](POSTGRESQL_GUIDE.md#docker-ci).

## Settings storage and maintenance

SQLAlchemy 2 maps both tables and manages a bounded, lazy Psycopg 3 pool per worker. Each save uses one session transaction for the settings upsert and the foreign-key-linked snapshot. PostgreSQL supplies the saved timestamp. Streamlit explicitly requests recent history over HTTP. The restricted runtime can select and append history but cannot edit it. Only the one-shot maintenance service applies Alembic revisions. See the [upgrade procedure](POSTGRESQL_GUIDE.md#upgrade-an-existing-volume).

## Local HTTP reverse proxy

    127.0.0.1:8080 → nginx → dashboard:8501 → api:8000 → db:5432
                         frontend      application    database

Each network connects adjacent services. The internal database network also
accepts the explicit maintenance job. Neither Nginx nor Streamlit receives a
database secret. The dashboard calls FastAPI server-side. Nginx has a single
application upstream and no API route.

Nginx accepts localhost and 127.0.0.1 with the browser's port. A URI-less
proxy_pass preserves paths and queries. The header allowlist passes Origin,
cookies, XSRF and WebSocket negotiation fields and rebuilds forwarding data
from the connection. Streamlit retains its own CORS and XSRF checks.
The 11 MiB request ceiling includes multipart framing around the configured 10 MB upload limit.
Streaming requests and responses avoids proxy buffering. Temporary files
are confined to memory-backed storage.

Docker DNS refreshes the shared upstream every five seconds. During replacement
requests may fail briefly. Existing sessions and uploads cannot survive a
dashboard process restart. The proxy never requires database readiness.

## Optional local TLS termination

The [HTTPS override](HTTPS_GUIDE.md) changes only Nginx. Both modes share
the proxy, resolver, header allowlist and upload policy in the two Nginx
includes. The TLS listener accepts TLS 1.2 and 1.3 on container port 8443.
Port 8080 returns 308 to one of two literal identities and the configured
external TLS port. Only the numeric port is substituted at startup. Request
variables remain under Nginx control. Container loopback port 8081 checks
Nginx and the upstream independently of external trust and redirects.

Browser HTTPS/WSS ends at Nginx. Nginx reads plaintext and forwards HTTP/WS
on frontend. The dashboard calls HTTP on application. Database transport
is unchanged. These networks restrict reachability but do not give end-to-end
encryption. Even TLS on every hop would allow each terminating proxy to see
plaintext. True end-to-end protection would require the intended recipient
to decrypt the payload without intermediaries holding the decryption key.

The issuer lives on the host outside the checkout. Only the server deployment
tree is mounted read-only. A private parent restricts local traversal and
the Nginx supplementary group permits server key reads. The browser test
uses temporary user trust. No service receives the CA key or a new trust root.

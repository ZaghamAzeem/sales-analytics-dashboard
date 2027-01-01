# Sales Analytics Dashboard 2.1.0

[Version history](CHANGELOG.md)
[Optional local HTTPS and certificate management](docs/HTTPS_GUIDE.md) · HTTP stays the default. Use the override for trusted HTTPS and WSS on loopback port 8443.


This local Streamlit app turns a retail sales CSV into a report on revenue, units sold,
transactions and the products generating the most revenue. It runs without a database,
cloud account, paid API or Codex session.

## Features

- Validate a sales file and identify invalid fields before calculating results.
- Review four KPI cards, a product revenue bar chart and a daily revenue line chart.
- Filter the report by product and date, inspect individual sales and export the selection.
- Compare filtered revenue with an optional target and see the shortfall or excess.
- Customize the company name and currency display. Optionally save one shared profile through FastAPI.

## Technology stack

Python 3.12 runs the application. Streamlit serves the interface, Pandas processes
sales records and Matplotlib renders the charts. The test suite uses pytest,
unittest and Streamlit AppTest. See [runtime dependencies](requirements.txt)
and [development dependencies](requirements-dev.txt) for pinned versions.

## Using the dashboard

Use **Load sample data** to explore the fictional retail sales in PKR or upload a UTF-8 CSV
up to 10 MiB. The sidebar accepts both header formats shown under **CSV format**.
Choose products and an inclusive date range to update all cards, charts and records.
An empty product selection includes every product. Use **Reset filters** to start over.

Under **Settings**, set the company name, currency label and optional revenue
target for this session. Enter a positive amount such as `150,000.00` and press
Enter. Clear it to hide the comparison. Invalid targets leave sales reports usable.
Filters update actual revenue, achievement, remaining and excess amounts against
the same target. The bar fills at 100% while the percentage can exceed 100%.
Resetting filters keeps settings. A new session starts with defaults.

In Compose, **Save settings** stores just the company name, display currency
and optional target. PostgreSQL records the save time. If the shared profile
exists, click **Save settings** again to confirm replacement. **Load saved settings**
restores those fields without changing uploads or filters. If your entries differ
from the defaults and saved profile, click Load again to confirm replacement.
Editing a field cancels a pending confirmation. Nothing saves or loads automatically.

**Recent settings history** retains a snapshot for every successful save. Select **Refresh history** to see the newest ten without replacing your draft.

A success message includes the saved timestamp. If a save cannot be confirmed,
check the saved profile with Load before retrying. Outages leave the current
entries usable. Without `SALES_API_URL`, both buttons are disabled and settings
stay in the session.


Changing labels does not convert prices. **Download CSV** exports matching rows
in source order with calculated revenue. Extra columns are omitted and formula-like
text is prefixed with an apostrophe. Sales records stay in session memory only.

The sample should show **PKR 119,600**, 18 units, four transactions and Monitor
as the revenue leader. Each row's revenue is quantity multiplied by unit price.

### Try the target panel

Load the sample and enter a target of 150,000. Actual revenue of 119,600
gives **79.73%** achievement and **30,400** remaining. Change the target to
100,000 to see **119.60%** and **19,600** exceeded. Filter to Keyboard to
see 20,000 of that same 100,000 target. With no matches, actual revenue is
zero and the full target remains. The CSV still contains only matching sales.

## Installation

From the project root, create and activate a Python 3.12 virtual environment.
If you already have one, run only the activation command.

**macOS or Linux**

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the application packages in the active environment.

```sh
python -m pip install -r requirements.txt
```

## Start the application

Run this from the project root so Streamlit loads the project configuration.

```sh
python -m streamlit run app.py --server.address=127.0.0.1
```

Open the URL printed in the terminal, usually http://127.0.0.1:8501.
Stop the server with Ctrl+C. For future sessions, reactivate the environment
and repeat the startup command.

## Configuration

The dashboard runs without a local environment file or credentials.

| Setting | Where to configure it |
| --- | --- |
| Company name, display currency, revenue target and filters | Use the sidebar. Settings stay local until explicitly saved. Filters always stay in the session. Currency changes labels only. |
| Shared theme, 10 MB upload limit and telemetry preference | Edit [Streamlit configuration](.streamlit/config.toml). Rebuild the image for bundled changes. |
| Runtime settings | The Dockerfile sets Matplotlib's headless backend and Python buffering and bytecode defaults. Use Docker environment variables for optional overrides such as Streamlit logging. The startup command fixes the internal address and port at `0.0.0.0:8501`. |
| Sensitive credentials | None required. Keep any future tokens, passwords or private keys in a secret store and mount them only where needed. The optional build-only CA bundle uses a BuildKit secret. |

Git ignores local `.env` and `.env.*` files except the safe [.env.example](.env.example)
template. Docker's build allowlist excludes all of them, including the template.
The dashboard does not load dotenv files automatically. See the
[Docker runtime example](DOCKER_GUIDE.md#optional-runtime-settings) for explicit loading.

## Run locally with Docker Compose

See the [PostgreSQL setup and migration guide](docs/POSTGRESQL_GUIDE.md). New installations start empty. Refresh history to see the last ten saved profiles. Use the sidebar buttons to save or load it.

Compose runs PostgreSQL and FastAPI. Streamlit waits for FastAPI health. Only Nginx
publishes a loopback port and proxies HTTP and WebSockets to Streamlit. The dashboard uses `SALES_API_URL=http://api:8000`
on the internal application network. Calculations send only filtered revenue and the target. Saving sends only the three profile fields.
If a request fails, the target panel warns that it calculated locally.
Leave `SALES_API_URL` unset for standalone use.

With Docker running and Compose v2 installed, run these commands from the repository root.

**Existing Lecture 7 volume?** Follow the [upgrade procedure](docs/POSTGRESQL_GUIDE.md#upgrade-an-existing-volume) before running the fresh installation commands below.

```sh
python3 scripts/setup_secrets.py
docker compose up -d --wait db
docker compose run --rm --build migrate
docker compose up --build --wait
docker compose ps
```

Open [the dashboard](http://127.0.0.1:8080). To use another host port,
run `NGINX_PORT=9090 docker compose up --build --wait` in a POSIX shell
and open http://127.0.0.1:9090. Only the Docker host can connect.

Run `docker compose logs nginx dashboard` to inspect startup and `docker compose down`
to clean up. Uploaded data stays in session memory. See the
[Compose guide](DOCKER_GUIDE.md#docker-compose) for details.

## Run locally with Docker

Use a recent Docker Desktop in Linux container mode or Docker Engine with
BuildKit and the Docker CLI. You need a running daemon, a free host port
8501 and internet access for uncached downloads. Python is bundled.
Run these commands from the folder containing the Dockerfile.

### Check Docker and build the image

```bash
docker version
docker build -t sales-dashboard:2.1.0 .
```

Check that Docker reports both Client and Server. For certificate errors or
a port conflict, see the [Docker guide](DOCKER_GUIDE.md).

### Start and open the dashboard

```bash
docker run -d --rm --name sales-dashboard -p 127.0.0.1:8501:8501 sales-dashboard:2.1.0
```

Open [the dashboard](http://127.0.0.1:8501) in a browser on the Docker host.
Select **Load sample data**. Expect PKR 119,600 in revenue and 18 units sold.

### Inspect the running container

```bash
docker ps
docker logs --tail 50 sales-dashboard
docker inspect --format '{{.State.Health.Status}}' sales-dashboard
docker port sales-dashboard
docker exec sales-dashboard id
```

Expect `healthy` after startup, a loopback binding and UID 10001.

### Stop the container

```bash
docker stop sales-dashboard
```

Docker removes the stopped container automatically. Run the startup command
again to create a new session from the saved image.

### Docker limitations

Access is local to the Docker host. The app has no authentication or persistent
session storage. Save exports before stopping. Rebuild and recreate the
container after code changes. Testing covered Linux amd64. See the
[Docker test report](DOCKER_TEST_REPORT.md) for coverage and gaps.

## Testing

Install the development dependencies and run the full suite from the project root.

```sh
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q
```

Pytest includes the original unittest cases. Version 2.1.0 includes 13 revenue target
cases and two Streamlit AppTest scenarios covering filters, session settings,
invalid input and recovery. The [original QA report](TEST_REPORT.md) describes
the earlier baseline.

For a broader review in Codex, invoke `$dashboard-qa` from this repository.
The [QA skill](.agents/skills/dashboard-qa/SKILL.md) checks the application
and writes a Markdown report. It does not push or deploy.

### Docker CI

[Docker CI](.github/workflows/docker-ci.yml) runs the Python suite above and
tests both Docker and Compose on pull requests targeting `main` and pushes to `main`.
The required `test` job uses only `contents: read`. It checks standalone
Streamlit, then tests Nginx recovery, browser uploads and the original dashboard and API checks with PostgreSQL
absent, including API outage and recovery. It then starts PostgreSQL 17
and tests schema constraints, restricted permissions, API and dashboard
settings, database outages, and persistence after replacing all containers.

Every attempt uses fresh random credentials and a separate Compose project
and volume. Failure diagnostics show counts only. Final cleanup checks the
volume name and ownership before removing it. See the [CI guide](DOCKER_GUIDE.md#docker-ci).
Buildx loads the image locally for testing and reuses layers through GitHub
Actions cache. See the [Docker guide](DOCKER_GUIDE.md#build-cache-and-base-image-updates)
for local pip caching and Python image updates.
Use **Actions → Docker CI → Run workflow**
to start a manual check. See the [Docker guide](DOCKER_GUIDE.md#docker-ci)
for failure diagnostics. The workflow never publishes an image or deploys the app.

## Directory structure

```text
sales-analytics-dashboard/
├── compose.yaml            Local Docker Compose services
├── app.py                  Streamlit entry point
├── .streamlit/config.toml  Theme and upload limit
├── dashboard/
│   ├── ui/                 Controls, charts and records
│   ├── validation/         CSV parsing and field checks
│   └── processing/         Calculations, filters and CSV export
├── data/
│   ├── sales.csv           Fictional retail sample
│   └── samples/sales.csv   Receipt sample
├── tests/                  Automated checks and invalid CSV fixtures
├── docs/                   Design and acceptance documents
├── requirements.txt        Runtime packages
├── requirements-dev.txt    Runtime and testing packages
├── AGENTS.md               Development conventions
└── TEST_REPORT.md          Original QA results
```

See the [requirements](docs/REQUIREMENTS.md), [architecture](docs/ARCHITECTURE.md),
[implementation plan](docs/IMPLEMENTATION_PLAN.md) and [acceptance criteria](docs/ACCEPTANCE_CRITERIA.md).

## CSV formats

Use one of these case-sensitive header sets. Dates use YYYY-MM-DD.

```csv
Date,Product,Quantity,Unit Price
```

```csv
transaction_id,date,product,quantity,unit_price
```

[Sales data](data/sales.csv) uses Pakistani rupees (PKR) for unit prices.
The [invalid test files](tests/fixtures/) use the same format with one type
of error per file.

The four-column sample counts one transaction per row. The five-column
receipt format counts distinct transaction IDs. Both use positive integer
quantities and nonnegative prices with up to two decimal places.

## Run the sample without Streamlit

Run this Python example from the repository root. Validation raises
`ValueError` for invalid files. Internal monetary columns ending in
`_minor` hold integer paise. Summary functions return amounts in rupees.

```python
from dashboard.validation.sales import load_sales
from dashboard.processing import sales

lines = sales.calculate_revenue(load_sales("data/sales.csv"))
products = sales.revenue_by_product(lines)
print("Revenue (PKR)", sales.total_revenue(lines))
print("Units", sales.total_units_sold(lines))
print("Transactions", sales.transaction_count(lines))
print("Top products", sales.top_products(products))
for group in (products, sales.daily_revenue(lines)):
    for label, amount in group.items():
        print(label, amount)
```

## Revenue targets in Python

Call `sales.analyze_revenue_target(119_600, 150_000)` using the import above.
Supply both amounts in the same major currency units as integers, floats or
`Decimal` values. A missing, nonnumeric, nonfinite or nonpositive target raises
`ValueError`. The result exposes `achievement_percent` (79.73 when displayed
to two decimals), `remaining` (30400), `exceeded_by` (0) and `status`
(`below_target`, `achieved` at equality, or `exceeded`). Percentages can exceed
100.

## Known limitations

- Near a target, two-decimal rounding can show 100.00% while the status
  remains **Below target**. Check the status and remaining amount. The progress
  bar can also understate an exact whole percentage by one point.
- Extremely large amounts can exceed decimal precision and lose cents.
- At 45 or more dates, multi-day chart segments omit point markers.

- Upload one UTF-8 CSV up to 10 MiB. A rejected file must be corrected before analysis.
- Use one currency per file. Display settings do not perform currency conversion.
- Retail files without receipt IDs cannot distinguish multiple lines on one receipt.
- Returns and negative prices are unsupported. Missing sales dates appear as gaps.
- A new session or server restart requires re-uploading data. The app has no built-in
  authentication. Keep it local unless access controls are provided separately.
- Browser QA covered desktop Chromium. Mobile layouts and concurrent workloads remain unverified.
- Matplotlib may emit NumPy date deprecation warnings during tests.

### Private container releases

[Publish private dashboard image](.github/workflows/publish-image.yml) handles
protected stable version tags separately from Docker CI. After an approved
release, an authorized client can pull the exact version, for example
`docker pull ghcr.io/zaghamazeem/sales-analytics-dashboard:2.1.0`.
This is an example version. Every release requires an approved commit
(`GHCR_APPROVED_SHA`). Only initial creation uses `GHCR_FIRST_PUBLISH_TAG`.
Follow the [environment setup](DOCKER_GUIDE.md#private-ghcr-releases)
before creating any tag. Clear both variables after the first run.

See [read-only verification of the existing v2.1.0 image](GHCR_VERIFICATION.md) for the manual audit and evidence.

## Revenue target API (optional)

The dashboard still runs independently. To run the API alone with Python 3.12,
install `python -m pip install -r requirements-api.txt` in a virtual environment,
then run `python -m uvicorn api.main:app --host 127.0.0.1 --port 8000`.
For Docker, use the following commands from the repository root.

```sh
docker build -f Dockerfile.api -t sales-api:lecture7 .
docker run --rm -p 127.0.0.1:8000:8000 sales-api:lecture7
```

In another terminal, check health and submit amounts in the same currency.

```sh
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/revenue-target -H 'Content-Type: application/json' \
  -d '{"actual":"75.00","target":"100.00"}'
```

Send only `actual` (zero or higher) and `target` (positive) as plain JSON
numbers or decimal strings. Use strings to avoid rounding in the client.
Each amount allows 1–18 whole digits and up to two fractional digits.
Signs, exponents and grouping separators are unsupported. The response contains
decimal strings for `achievement_percent`, `remaining` and `exceeded_by`, plus
`status` (`below_target`, `achieved` or `exceeded`). Errors include a JSON
`detail` field. Bodies above 4096 bytes return 413, unsupported media types
return 415 and invalid JSON or amounts return 422.

With `requirements-dev.txt` installed, run `python -m pytest -q tests/test_api.py tests/test_settings_api.py`.

## Settings API

The internal Compose API supports `GET /settings` and `PUT /settings` for a single shared profile. Readiness at `GET /ready/db` checks database access separately from `GET /health`. If PostgreSQL is unavailable, settings return 503 and revenue calculations remain available. See the [request format and transaction details](docs/POSTGRESQL_GUIDE.md#settings-api).

# PostgreSQL 17 for local training

Run these commands from the repository root on a POSIX host with Python 3 and Compose v2.

```sh
python3 scripts/setup_secrets.py
docker compose up -d --build --wait
docker compose ps
docker compose exec -u postgres db psql -U dashboard_app -d sales_dashboard -c '\d dashboard.dashboard_settings'
docker compose down
```

Standalone Streamlit needs none of these steps. Only the API joins both the default network and the internal database network. PostgreSQL listens at `db:5432` without a host mapping. The TCP health check waits for the final server because the temporary bootstrap server uses a Unix socket. It checks readiness only. The CI probe also verifies authenticated access and permissions. API health and revenue calculations remain independent of database readiness.

## Credentials

Setup silently creates two independent 256-bit random credentials and preserves valid files on repeat runs. Keep the ignored `secrets/` directory private (0700). Local Compose bind mounts retain host file modes. Individual files are read-only (0444) so different container UIDs can read them. The private parent blocks other local users. Never copy these files to a shared directory. Both Docker build contexts deny them.

The database mounts both files for initialization. FastAPI receives only the application file through `DB_PASSWORD_FILE` and uses `PGUSER=dashboard_app` for settings connections. Streamlit receives neither. Protect access to Docker itself. Use a trusted local machine and fictional settings only.

## First boot and later changes

On an empty `postgres_data` volume the official image initializes the cluster, creates the bootstrap administrator and creates `sales_dashboard`. It processes the read-only initialization files in filename order. The SQL transaction creates the login, schema, singleton table, timestamp trigger and grants. The shell script uses psql's password prompts over a pipe to set the application password without putting it in SQL text or command arguments.

The application can read the profile and insert or update only company name, currency and optional target. Omit the ID on insert. Its default and constraint enforce one row. PostgreSQL maintains the timestamp. No sales records, uploads or customer tables are involved.

An existing cluster skips initialization, even after editing scripts, replacing credentials or rebuilding containers. An interrupted first boot may therefore need manual repair. Keep the volume and its matching credentials together. For rotation, change the role password through an authorized administrator session and update the matching file, then recreate affected containers. Re-running setup cannot recover a lost password.

Use ordered, versioned migrations with a recorded schema version and a privileged maintenance role for existing databases. Back up and test before applying them. Bootstrap files alone cannot upgrade existing tables or transform existing rows. Ordinary `docker compose down` keeps the volume. Adding `--volumes` destroys project volumes and saved settings. Reserve that for disposable test projects.

Run `bash tests/database_probe.sh` on a fresh, healthy three-service test project. It checks isolation and exercises fictional values inside a rolled-back transaction.

## Settings API

Use the private Compose network with fictional values only. There is one shared profile and no user authentication. PUT /settings replaces the whole profile. The last committed write wins.

```json
{"company_name":"Training Shop","currency":"GBP","revenue_target":"150000.25"}
```

Send application/json (at most 4096 bytes). Use a printable, nonblank name up to 60 characters and PKR, USD, EUR, GBP, AED or INR. Omit the target or send null to clear it. A supplied target must be positive with 1–18 whole digits and at most two fractional digits. Plain JSON numbers are accepted. Decimal strings avoid client-side rounding. Unknown and duplicate fields are rejected. Invalid input returns 422, oversized requests 413 and unsupported media 415.

PUT returns 200 with the saved profile and database-generated updated_at timestamp. GET /settings returns the same representation, with money as a decimal string or null. Before the first save GET returns 404. GET /ready/db returns 200 when the application can read the settings table, including an empty table. Missing credentials, failed connections and database errors return a generic 503. The API container checks /health independently.

Each settings request opens a Psycopg 3 connection to db:5432 as dashboard_app using the mounted password. A single parameterized INSERT with ON CONFLICT and RETURNING handles creation and updates atomically. The connection context commits on success, rolls back on error and closes the connection. Connection and statement timeouts are three seconds each. Lock waits are limited to two seconds.

Docker CI runs tests/settings_probe.py against a disposable database before, during and after an outage. The online probe writes a fictional profile. Never run it against a shared database.

## Docker CI

The hosted job refuses to reuse a credentials directory, project containers, project networks or the expected database volume. It generates independent random passwords with `scripts/setup_secrets.py`. The application images use explicit build allowlists.

1. Start PostgreSQL after the two-service regression checks. Verify TCP authentication, database identity, restricted role flags, monetary precision and scale, schema constraints and forbidden operations. Roll back the SQL probe.
2. Check Git files and image archives for the generated credential values. Run the API probe on a new profile using fictional data.
3. Stop PostgreSQL. Verify that the API and dashboard report settings failures while revenue calculations work. Restart PostgreSQL and verify recovery.
4. Confirm the dashboard update and load it in a new session. Snapshot the API response including its timestamp. Remove all three containers without volume deletion. Verify the old IDs are gone and the volume identity persists. Start the services again and compare the entire profile.
5. On final teardown, remove only the verified disposable CI volume. Never run the write probes against a development or production database.

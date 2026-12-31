# Sales Analytics Dashboard · Lecture 7 integration QA

2026-12-31 UTC (runner clock), feature/postgresql-fundamentals, df46706 plus the uncommitted Lecture 7 changes. Linux amd64, Docker 29.9.2 with rootless VFS, Python 3.12.14, PostgreSQL 17.12. Scope covers the three-service training stack with fictional data. Runtime behavior passed under a local storage override. Standard image packaging remains to be checked in GitHub Actions.

## Passed tests

The initial Docker container and volume inventories were empty. The isolated project dashboard-ci-1798689218-31376 had fresh random secrets and a new postgres_data volume. The following checks exited 0.

| Check | Observed evidence |
|---|---|
| Host regressions | With a warm writable Matplotlib cache, `python -m pytest -q` passed 125 tests in 7.96 seconds with 60 deprecation warnings. `python -m pip check` found no dependency conflicts. |
| Initialization, health and schema | `docker compose up -d --no-build --wait` and `bash tests/database_probe.sh` verified healthy services, empty profile, singleton, blank name, invalid currency, optional and positive target, exact maximum cents and transaction rollback. |
| Least privilege | TCP authentication succeeded. The API session reported sales_dashboard and dashboard_app, without superuser, database creation, role creation, replication or row-security bypass. DELETE and CREATE TABLE were denied. |
| Save, load and update | `tests/settings_probe.py online` verified initial 404, create, read-back, timestamp update, optional target clearing and invalid target rejection. An apostrophe in the name round-tripped. A separate parameterized update stored SQL-like text literally and rolled back successfully. |
| Outage and recovery | Stopped only db. The offline API and UI probes returned expected failures for settings, no false success, and working revenue calculations. Restarted db without restarting FastAPI. The recovered probe read the previous profile. |
| Streamlit | `tests/settings_ui_probe.py online` confirmed replacement and loaded Fictional Retail, EUR and 150000.75 in a fresh session with no sales rows. |
| Full recreation | `bash tests/recreate_stack.sh` captured the entire HTTP profile, verified the mounted volume, ran Compose down without volume deletion, checked all old container IDs were absent, then recreated all services. Volume name, creation time, project label, all settings and exact updated_at matched. All services returned healthy. |
| Networking and calculations | API and db had no host mappings before or after recreation. Dashboard used 127.0.0.1 ports 32772 then 32773. `tests/compose_probe.py` passed online and recovered including target calculations. |
| Standalone | With SALES_API_URL unset, Streamlit AppTest verified disabled persistence controls, PKR 119,600.00 and 119.60% against 100000. |
| CI checks | Workflow YAML parsed, recreation shell syntax passed and `git diff --check` passed. |

After verification, Compose down stopped the stack. Only the new test volume was explicitly removed after checking its project label. Final volume inventory was empty. Temporary runtime files and QA containers were removed.

## Failed tests

No final application assertions failed. The initial local repackaging assigned the dashboard home to root and caused a Streamlit permission error. A temporary home owned by UID 10001 resolved it. Local directory exports stalled and were replaced with successful Docker build tar exports.

## Untested functionality

GitHub Actions was not run. The standard three unmodified images were not run together locally. Browser interaction was covered by Streamlit AppTest only. No external service was deployed.

## Security concerns

`python tests/check_compose_secrets.py` checked the generated secret values against Git-listed and nonignored working files and the three local test image archives. An additional scan checked 32,889 mounted runtime files. No matches were found. Git ignores the secret files. The API had only the application secret and the dashboard had none. This is a targeted check for the generated values, not an audit of unrelated credentials or historical commits.

## Performance concerns

VFS had 813 MiB free at entry. To avoid exhausting storage, the local project used repackaged root filesystems with each /usr tree mounted read-only. Application files came from the repository Dockerfile build exports. The PostgreSQL index, amd64 manifest, config and layers were checked against the pinned digest chain before unpacking. The standard Compose network, bootstrap files, database volume and service commands were retained. No load test was requested.

## Remaining limitations

The local workaround changes layer layout and filesystem ownership. Production image provenance and final packaged permissions remain outside this run. The single profile is shared and intended for fictional training data.

## Recommended improvements

Run Docker CI on the standard runner before merging. The workflow now guards against pre-existing test resources, scans the regular image archives and repeats the full container recreation check with the original named volume.

## CI follow-up

The updated host suite passed 131 tests, including six cleanup and log-safety cases. The expanded role and schema checks passed on a separate temporary PostgreSQL 17.12 cluster. Local Docker cleanup passed with both a newly created disposable volume and an absent volume. Actionlint passed. See [Docker test evidence](DOCKER_TEST_REPORT.md#lecture-7-docker-ci-revision) for the scope and outstanding hosted checks.

## Lecture 9 — reverse proxy verification

Branch `feature/nginx-reverse-proxy`, base `1314763`. The Python 3.12 host
suite (`python -m pytest -q`) exited 0 with 150 passes and 60 warnings,
including dependency deprecations. `python -m pip check` and
`docker compose config --quiet` exited 0. See the
[local Docker evidence](DOCKER_TEST_REPORT.md#lecture-9-local-verification)
for the browser, traffic, recovery and upload boundary results.

The initial full-stack attempt exhausted local rootless Docker VFS storage.
The required Docker CI job uses a fresh project and disposable credentials
to check all services, migration, restore, settings history and persistence.
It tests API path isolation before and after complete container replacement.
Image scanning checks for the generated credential bytes in six image roles,
including the standalone build and Nginx. This does not detect arbitrary
unrelated secrets. Browser coverage uses Linux Chromium with fictional data.
No cross-browser, production load or cloud deployment claims are made.

The isolated three-service rerun verified Nginx syntax, dashboard stop/start,
changed-IP recovery without proxy restart, Chromium HTTP 101 and CSV transfer.
The first write isolation assertion expected 405 without a token and observed
403. Direct Streamlit probes confirmed XSRF rejection precedes dispatch.
The revised probe requires 403 without a token and 405 with a valid token
for POST and PUT. GET requests to the internal API paths returned the same
HTML as the Streamlit root. No security setting was changed.

Hosted [run 52978843217](https://github.com/ZaghamAzeem/sales-analytics-dashboard/actions/runs/52978843217)
passed Nginx syntax but Playwright 1.55 could not install dependencies on
Ubuntu 26.04. CI now requires the runner's installed Chrome or Chromium
and records its version. Missing browser support fails the job.

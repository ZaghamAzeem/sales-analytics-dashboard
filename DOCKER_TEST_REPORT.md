# Sales Analytics Dashboard 2.0 Docker QA

2026-12-29 UTC (runner clock) · Linux amd64 · Python 3.12.14
Branch `feature/docker-containerization` at `bebc8bb`. The tested working tree included a modified README and untracked Dockerfile and .dockerignore.

**Pass for local use within the tested scope.** Evidence comes from a local Docker build, fresh container, process and file inspection, repository tests and headless Chromium. No image was published or deployed.

## Passed tests

**Automated suite.** In the isolated host development environment, `python -m pip check` and `python -m pytest -q` exited 0. All 42 tests passed in 5.32 seconds with zero skips, failures or errors. Coverage included validation, sales calculations, filtering, reset, session settings and recovery after an invalid target. The 52 warnings concern deprecated NumPy timedelta handling in Matplotlib.

**Container checks.** The following commands exited 0.

| Check | Evidence |
|---|---|
| Build | `docker build -q -t sales-dashboard:2.0 .` produced image `44e5e4abf245` using available cache. |
| Startup | `docker run -d --name sales-review-qa -p 127.0.0.1::8501 sales-dashboard:2.0` started `6f4f91617775` on loopback port 32768. Logs confirmed Streamlit startup. |
| Dependencies | In-container `pip check` found no broken requirements. Streamlit 1.50.0, pandas 2.3.3 and Matplotlib 3.10.8 matched the pins. |
| Process and health | PID 1 had effective UID 10001 in /proc/1/status. Docker reported healthy. GET /_stcore/health returned HTTP 200 and `ok`. |
| Shutdown | `docker stop -t 15 sales-review-qa` logged “Stopping...”. Docker recorded exit 0 and no out-of-memory kill. The QA container was removed. The original sales-dashboard remained healthy. |

**Browser checks.** Playwright drove Chromium against the QA container. The fictional sample loaded. Downloading the CSV and independently summing quantity times unit price over four rows gave PKR 119,600, matching the dashboard.

| Target (PKR) | Expected and observed achievement | Expected and observed outcome |
|---:|---:|---|
| 100,000 | 119.60% | Exceeded by PKR 19,600 |
| 150,000 | 79.73% | PKR 30,400 remaining |

## Failed tests

No application failures observed. Two browser script attempts exited 1 because the download selector matched two elements and then selected the hidden one. Selecting the visible button succeeded with exit 0 and verified the exported data.

## Untested functionality

The full pytest suite ran on the host. Browser testing focused on sample data, targets and export. Repeat file uploads, filters, keyboard navigation and narrow-screen checks in Chromium for broader end-to-end coverage. A cache-free build was outside this run.

## Security concerns

No confidential application files detected. The 14 regular files under /app matched the exact allowlist and local SHA-256 checksums. A filename-only credential pattern search found no matches in runtime source, configuration, requirements or data. Dockerfile review confirmed explicit source selection. These checks cannot rule out disguised secrets, sensitive content embedded in approved files or issues in third-party layers.

## Performance concerns

The four-row sample provides no load or concurrency evidence. No performance threshold was evaluated.

## Remaining limitations

The build reused local cache. A fresh runner on this network may need the trusted CA bundle documented in README.md. Matplotlib deprecation warnings remain.

## Recommended improvements

1. Repeat the build with an empty cache on an isolated runner and verify health and sample export.
2. Scan all image layers for secrets before wider distribution. Retest the UI suite after evaluating a Matplotlib compatibility update.

## Local Docker CI validation on feature/docker-github-actions

The workflow passed actionlint 1.7.7, YAML parsing and Bash syntax checks.
No GitHub Actions run was triggered. Docker build checks passed. With an
initially empty image store, the standard build failed TLS verification
during pip install. The retry reused cached layers and succeeded with the
guide's build-only `pip_ca` mount. CI uses the standard build.

Two local runs timed out in the initial-screen AppTest after three seconds.
A rerun passed. With a writable Matplotlib cache prepared before pytest,
all 42 tests passed with 52 warnings. No test timeout or assertion changed.

The workflow's runtime commands passed locally against `sales-dashboard:ci`.
Docker reported healthy, HTTP returned 200 and `ok`, and PID 1 ran as UID
10001. Host and container pip checks passed. Logs displayed and cleanup
removed the test container. This check did not repeat browser QA or the
file inventory. Hosted triggers and runner behavior remain untested.

## BuildKit optimization comparison against b6af13c

Local rootless Docker with VFS storage, one run per case. The baseline came
from a Git archive. Both builds resolved the same Python 3.12.14 slim digest
and used the host CA bundle through the build-only `pip_ca` secret. Each
layer-cache bypass (`--no-cache`) was followed by an unchanged rebuild on
the same builder. The pip mount was new for the optimized build. These were
not fresh machines. Host test setup overlapped part of the baseline build.

| Measurement | Original | Optimized |
| --- | ---: | ---: |
| Image size in bytes (Docker inspect) | 671,458,413 | 671,458,413 |
| Build without layer reuse | 99.550 s | 79.135 s |
| Unchanged rebuild | 1.352 s | 1.077 s |
| From docker run invocation to HTTP 200 and ok | 24.028 s | 39.573 s |

Timing includes local storage and scheduling overhead. VFS copies image
files during container creation. These individual timings cannot establish
a repeatable speedup or startup regression.

Both containers reached healthy on separate ephemeral loopback ports.
Startup logs showed Streamlit serving normally. PID 1 effective UID was
10001. Both passed pip check, had matching pip freeze output and contained
exactly the 14 allowed files under /app. Streamlit AppTest inside each
container verified the sample total of 119,600, targets above and below
filtered revenue, settings and filters. A separate CSV check verified
the revenue header and sample row count. Both exited with code 0 after
docker stop and were removed. Browser download interaction was not retested.

Host pip check and 42 tests passed with 52 warnings using a temporary
Python 3.12 environment. Docker build checks and actionlint 1.7.7 passed.
Hosted cache export, restoration and timing require a GitHub Actions run.

### Bytecode experiment

Simultaneous benchmark images initially exhausted local Docker storage.
After removing only temporary benchmark artifacts, sequential retries passed.
A temporary Dockerfile using pip `--no-compile` produced a 590,670,954-byte
image. It reached HTTP readiness in 22.011 s and passed the same checks.
The pip log contained 81 cache hits including package metadata.

Timing a fresh `docker exec` Python process importing pandas, streamlit and
matplotlib.pyplot took 5.503 s originally, 3.607 s optimized and 7.386 s
without precompiled bytecode. These single samples include process launch.
The smaller image saved 80.8 MB but showed slower imports. Retain compilation
because the runtime disables writing bytecode and fresh processes would
repeat that work. HTTP readiness alone does not measure dashboard imports.

### Cache invalidation checks

Temporary copies of the optimized build context kept source edits out of
the checkout. Adding a comment to app.py took 29.372 s to rebuild and
BuildKit marked the pip layer CACHED. Then adding a comment to requirements.txt
took 72.498 s. Pip ran again and logged 84 cached items including metadata.
This exercised invalidation with the same package versions. No matching
original-image edit timings were collected before the storage cleanup.

## Private release workflow validation

Actionlint 1.7.7 and Bash syntax checks passed. Local tests accepted stable
versions and rejected malformed, prerelease and unprotected tags. Ancestry
checks used HEAD as a stand-in for a resolved tag, with origin/main and an
older parent as positive and negative cases. No release ref was created.

A local build using the build-only pip_ca mount and source and revision
labels passed Docker checks. The workflow test script used its local image
ID in place of the test tag. Docker health, HTTP 200 with ok, PID 1 UID 10001,
pip check, cleanup, archive checksum and same-engine load by ID passed.
Simulated registry tests covered a missing version, matching and conflicting
IDs, public visibility, denied lookup and a failed pull. The prior 42-test
host run covers the unchanged app. No new host suite or hosted run occurred.

Cross-runner artifact transfer, GitHub protection settings, package access,
visibility, authentication, push and retrieval from real GHCR remain untested.

## Lecture 5 — local Compose validation

Docker Engine 29.9.2 and Compose v2.40.3 ran on Codex Cloud with Python
3.12.14. The existing virtual environment lacked pytest. A temporary
environment with requirements-dev.txt passed pip check. The first run
failed the initial screen test with a read-only Matplotlib cache location.
With a writable MPLCONFIGDIR and the CI font-cache warmup, all 49 tests
passed with 52 Matplotlib deprecation warnings.

Dockerfile checks passed without warnings. The initial build failed PyPI
certificate verification. Retrying the guide's BuildKit pip_ca secret
command with the host CA bundle built sales-dashboard:2.1.0 locally.
Compose reused cached layers for both builds. A cold Compose build without
the local CA workaround remains unverified on this network.

- Compose resolved unset and empty DASHBOARD_PORT to 8501. Separate projects
  reached healthy on 127.0.0.1 ports 8501 and 18501 with HTTP 200 and
  `ok` at /_stcore/health.
- Startup logs showed Streamlit on 8501. PID 1 ran as UID 10001. Container
  pip check passed, /app held the 14 expected files and there were no mounts.
- In-container AppTest verified sample revenue, target progress above and
  below 100%, filters and reset. A filtered CSV round trip passed.
- Restart returned to healthy. Stop exited 0. This plugin rejected
  `start --wait`, so we used `start` followed by `up --wait` successfully.
  Compose down removed the test containers and networks.
- The new Docker CI step passed locally with the local test image.
  Hosted Actions and interactive browser testing were not run.

### Follow-up Compose runtime regression

Docker Engine 29.9.2 and Compose v2.40.3 ran the isolated project
`l5audit7c91`. With DASHBOARD_PORT unset, `docker compose config` resolved
the repository Dockerfile and loopback port 8501. `docker compose build`
succeeded with 12 cached steps. Both runs used image ID `541d887b0368`.
This run did not exercise a cold dependency install.

For each configuration, `docker compose up -d --wait --wait-timeout 120`
succeeded. Compose ps showed healthy, logs (--tail=50) showed Streamlit
on internal port 8501, and `docker compose port dashboard 8501` agreed
with Docker's complete published port list.

| DASHBOARD_PORT | Only host binding | GET /_stcore/health | PID 1 effective UID | Container pip check | Exit on down |
|---|---|---|---|---|---|
| Unset | 127.0.0.1:8501 | 200, ok | 10001 | Passed | 0 |
| 18501 | 127.0.0.1:18501 | 200, ok | 10001 | Passed | 0 |

The UID came from /proc/1/status. After each `docker compose down`,
Docker events confirmed exit code 0 and project-label queries found zero
containers and networks. Images were retained.

Host Python 3.12.14 passed `python -m pip check`. With a writable
MPLCONFIGDIR, `python -m pytest -q` reported 49 passed in 4.26 seconds
and 52 Matplotlib warnings about deprecated NumPy timedelta behavior.

### Compose CI integration

A local harness parsed docker-ci.yml and confirmed that all original test
steps matched HEAD. It ran the five added shell steps with isolated project
names and simulated Actions step conditions. The cached Compose build reached
healthy on 127.0.0.1:32768. HTTP 200 with body `ok`, PID 1 effective UID
10001 and container pip check passed. A second run deliberately expected
UID 10002 in the harness to trigger a failure. Both runs printed Streamlit
logs and left zero project containers and networks. The host suite passed
49 tests with 52 deprecation warnings. Hosted Actions remains untested.

## Lecture 6 standalone backend checks

On `feature/advanced-docker-compose`, the first endpoint test run failed to
import the missing API. After implementation, all 33 API tests passed.
The existing initial-screen AppTest exceeded three seconds twice. With a
writable, prewarmed temporary MPLCONFIGDIR the full suite passed (82 tests).
Host and backend container pip checks passed.

Dockerfile.api passed build checks. The first pip download failed TLS
verification. The documented BuildKit pip_ca secret resolved it. The first
container failed to import api.main because directory traversal permissions
were missing. After correcting COPY permissions and reusing the cached pip
layer, sales-api:lecture6 was healthy on a temporary loopback port as UID
10001. Only the five allowlisted Python files appeared under /app. Uvicorn
listened on 0.0.0.0:8000. Live requests confirmed health, a one-cent
shortfall above 2^53 and HTTP 422 for negative actual revenue. Shutdown
completed cleanly and test containers were removed. Dashboard browser
checks and Compose integration were outside this backend-only run.

## Lecture 6 Compose integration

Local pytest passed 96 tests with 60 Matplotlib deprecation warnings using a
writable MPLCONFIGDIR. Docker build checks and Compose validation passed.
Both images built with cached dependency layers. Compose waited for API health
before starting Streamlit. Both services ran as UID 10001 and passed pip check.
The dashboard inventory included the client and fictional sample. Only
Streamlit published a loopback port and its health endpoint returned ok.

Inside the dashboard container, 75 against 100 returned 25 remaining remotely.
Streamlit AppTest showed 119.60% for the sample against 100000 without warnings.
Stopping the API preserved the result and displayed the local calculation warning.
After API restart the client resumed remote analysis. The test project and network
were removed. GitHub Actions and browser automation were not run.

## Lecture 6 complete integration run (2026-12-30 UTC, Docker clock)

All 15 checks passed locally on the uncommitted feature/advanced-docker-compose
working tree with Compose v2.40.3, project l6qa45721 and DASHBOARD_PORT=0.
Only fictional inputs and the bundled sample (PKR 119,600) were used.

| Check | Observed result |
|---|---|
| 1. Configuration | `docker compose config --quiet` succeeded. |
| 2. Images | `docker compose build` built both images using cached layers. |
| 3. API readiness | API started at 13:42:10.719 UTC and passed its probe at 13:42:16.524 UTC. |
| 4. Startup order | Compose reported API healthy before starting the dashboard at 13:42:16.969 UTC. |
| 5. Service listing | `docker compose ps` showed both healthy. Streamlit returned ok on 127.0.0.1:32771. |
| 6. Internal health | Direct GET from dashboard to http://api:8000/health returned healthy JSON. |
| 7. Calculations | Against 100, actuals 75, 100 and 125 returned 75%, 100% and 125%, correct statuses and respective remaining/excess pairs 25/0, 0/0 and 0/25. |
| 8. Rejection | Negative and boolean actual values each returned 422 with JSON detail. |
| 9. Remote UI | Target 100,000 displayed 119.60%, one remote call, zero local calls and no warning. |
| 10. Isolation | API port 8000 had a null host binding and docker port returned no mapping. |
| 11. Privileges | Both PID 1 effective UIDs were 10001. Both pip checks passed. |
| 12. Outage | After stopping api, target 200,000 displayed 59.80%, one remote attempt, one local calculation and a visible local fallback warning. Revenue stayed unchanged. |
| 13. Recovery | Restarted api and waited for health. Target 119,600 displayed 100.00% remotely with no local call or warning in the same session. |
| 14. Standalone | Host AppTest with SALES_API_URL unset showed 119.60% for 100,000 with one local call, zero remote calls and no warning. |
| 15. Cleanup | Compose down removed both containers and the network. No project containers, networks or volumes remained. Local images were retained. |

Host pytest passed 96 tests in 9.36 seconds with 60 Matplotlib deprecation
warnings. Host pip check passed. The first urllib health probe received HTTP
403 with automatic proxy handling. A direct probe with ProxyHandler({}) passed.
The application already connects directly. No application changes were needed.

UI checks used Streamlit AppTest with call counters wrapping real functions
inside the dashboard container for checks 9, 12 and 13. They exercised one
session across the outage. Browser rendering, cold builds and remote CI were
not tested in this run.

## Docker CI extension review

Local regression run passed 96 tests with 60 Matplotlib deprecation warnings.
Host pip check passed. Parsed workflow YAML and checked shell syntax with
bash -n. Both Compose images built with cached layers. A duplicate local start
during initial creation hit a name conflict. After initialization the sequential
workflow commands passed on 127.0.0.1:32772 with both services healthy, UID
10001, clean dependency checks and no published API port.

The new probe passed online, offline and recovered. Each online phase checked
service DNS, health, exact 75/100 results and three 422 responses. AppTest
verified 119.60% remotely, 59.80% with visible fallback and 100.00% remotely.
As a negative control the offline probe failed as expected against a healthy API.
The local harness then ran the workflow log and teardown commands. Both services
produced counts only. A synthetic private marker was excluded. No project
containers, networks or volumes remained.

This replay covered Compose commands and fresh AppTest sessions. GitHub runner
conditions, the standalone Docker job steps and browser rendering were not
executed in this replay. Only docker-ci.yml changed under workflows.

## Lecture 7 PostgreSQL foundation

On feature/postgresql-fundamentals, Docker Hub's 17.12-bookworm and 17-bookworm index digests matched the Compose pin. Docker confirmed the digest and the server reported 17.12. The isolated lecture7check database was healthy with no published port. The initial private bootstrap directory blocked access, so setup now sets the public scripts' modes. The SQL probe passed over TCP as dashboard_app, including blocked DELETE and CREATE, singleton enforcement, value constraints and exact cents. A fictional Training Shop profile survived removal and recreation of db with its volume. The disposable volume was then removed.

Docker build checks passed. The default pip build failed TLS validation. Both application builds succeeded using BuildKit cache and the pip_ca build secret with the host CA bundle. In a separate run without db, the API and dashboard were healthy as UID 10001. The API could read its application secret only and could not write it. Streamlit had no secrets directory. Checked runtime file inventories, pip consistency, dashboard startup logs, loopback binding and the online Compose probe. The host suite passed 98 tests with 60 warnings after earlier three-second AppTest startup timeouts during Docker work. Host pip check passed.

The rootless VFS runner had limited disk space, so database and application checks ran separately. The combined three-service probe is wired into Docker CI and has not run end to end here. No browser release review, image publication or deployment was performed.

## Lecture 7 Psycopg integration

All 23 new API tests failed before implementation. After implementation 56 focused API tests and the full 121-test suite passed (60 warnings in the full suite). The release shell checks, Compose validation, API Dockerfile check, cached API build with the host CA BuildKit secret and host/container pip checks passed.

A temporary PostgreSQL 17.12 cluster used the project SQL and restricted application login over loopback via PGHOSTADDR. The HTTP settings probe passed online, during a database shutdown and after restart. It verified exact cents, an absent profile, update and persistence, and continuous health and revenue service.

Docker VFS exhausted disk during simultaneous application container creation. The rebuilt API container passed the database-offline probe with its mounted secret. The host Streamlit AppTest harness mapped the API hostname to a temporary loopback port and passed online, offline and recovery checks. The test stack was removed. The full three-service Docker DNS path remains for CI.

## Streamlit settings integration

The new tests initially failed on the missing buttons and conditional PUT. The 27 focused settings tests subsequently passed. Streamlit AppTest against FastAPI and the local PostgreSQL 17.12 test cluster passed with the database offline and online, including confirmed replacement, loading into a fresh session and keeping sample totals during an outage. The full suite passed 125 tests with 60 warnings using a writable, warmed Matplotlib cache after two initial-screen timeouts with the default read-only cache location. No timeout was changed.

Host pip check, Compose validation, docker build --check and the cached sales-dashboard:2.1.0 image build passed. The VFS workspace had only 813 MiB available after the build. The rebuilt dashboard container and simultaneous three-service stack were not run locally. Docker CI now runs the UI probes in the isolated stack.

## Lecture 7 Docker CI revision

The workflow preserves the required `test` job and completes the original two-service outage and recovery cycle before adding PostgreSQL. Local verification passed actionlint 1.7.7, Compose configuration validation, shell syntax checks, the release regression script and pip check. The Python suite passed 131 tests with 60 warnings in 8.47 seconds using a warmed Matplotlib cache. The expanded SQL probe ran as dashboard_app on a fresh local PostgreSQL 17.12 cluster and rolled back to an empty table.

A disposable Docker volume with both Compose ownership labels was removed successfully. Repeated cleanup passed with the volume absent. Mocked Docker cases verified refusal for incorrect project and label values. A synthetic log test verified only fixed counters were emitted. No pre-existing volume was removed.

These checks supplement the earlier three-service runtime exercise with repackaged images. The revised workflow has not run on GitHub-hosted runners. The unmodified three-image configuration and interruption handling there remain unverified.

## Lecture 8 local verification

Branch `feature/advanced-postgresql` based on `977347d`. The host suite passed 149 tests with 60 Matplotlib/NumPy deprecation warnings. Dependency checks passed on the host and in the API and standalone dashboard. Compose configuration and all three Dockerfile checks passed.

Docker used its local build cache and the host CA bundle as a build-only pip_ca secret after the default certificate chain failed. The combined build exceeded local VFS disk space. After clearing build caches, the API, maintenance and dashboard images built in stages under local QA names. No release image was published or retagged.

- Disposable PostgreSQL 17.12 passed fresh migration and repeat execution. A temporary cluster loaded the original Lecture 7 fixture. Empty and populated adoption, exact timestamp and maximum Decimal preservation, single backfill, drift and unknown revision rejection, dump and separate database restore passed. A restricted save after restore succeeded.
- FastAPI ran as UID 10001. Forced history failures rolled back creation and replacement. Concurrent first saves against an empty schema copy returned 200 and 412 with one snapshot. Concurrent replacements, five-connection limit, session release, foreign key and permission checks, outage and restart recovery passed.
- Local runs of the CI-only shell probes used the isolated lecture8qa project name in temporary copies. The repository scripts require CI project names. The database volume was preserved.
- Standalone Streamlit passed loopback health, UID, inventory, sample totals, targets above and below revenue, filtering, export control availability, offline calculation and settings fallback. The test container stopped and was removed.
- Hosted Actions, simultaneous three-service Compose recreation, the image archive secret scan and live Streamlit-to-FastAPI history retrieval remain unverified locally. Host AppTest exercised history using simulated HTTP responses.

## Lecture 9 local verification

Base 1314763, Python 3.12.14, Docker 29.9.2 (rootless VFS), Compose 2.40.3.
All inputs were fictional. Host pytest passed 150 tests with 60 warnings.
Host, API and dashboard pip checks passed. Docker build checks passed for
the dashboard. The default container trust store failed to verify pip TLS.
All three images built with the existing pip_ca BuildKit secret supplied
from the host CA bundle. Builds reused cached layers. No CA was added to
the application sources. Standalone Streamlit reported healthy on a free
loopback port, served ok as UID 10001 and stopped cleanly.

Nginx 1.30.9 Alpine passed nginx -t as UID 101. The three running services
in dashboard-ci-9-1 published only 127.0.0.1:18089. Both health endpoints,
security headers, 400 for an invalid host, 403 for a foreign WebSocket
origin, 413 for excessive Content-Length and the log canary check passed.
An isolated echo upstream on the frontend network verified encoded paths,
repeated query keys, Host with port and replacement of spoofed forwarding
headers through the default 8080 binding. The dashboard replacement probe
reserved the old IP and observed recovery without proxy restart. API online,
offline and recovered probes passed.

Playwright with system Chromium verified a working WebSocket, fictional
sample interaction, rejection at 10,000,001 bytes, upload at 10,000,000
bytes and CSV download. The initial 10 MiB browser case was rejected by
Streamlit before upload. The Python validator separately passed the 10 MiB
boundary and rejected one additional byte.

The Docker filesystem filled during full stack setup. After clearing the
build package cache and removing temporary PostgreSQL and maintenance images,
local checks excluded the running database. Full database isolation, migration,
history, persistence and whole-stack recreation require the updated CI run.
GitHub Actions was not executed. Test containers and networks were removed.

## Lecture 10 local verification

Tested the uncommitted HTTPS changes based on 721d30b on Linux, rootless
Docker with VFS and Compose v2.40.3. The host suite passed 151 tests with
60 warnings after the CI font cache warm-up. An initial cold run timed out
on the first Streamlit AppTest. Host and dashboard pip checks passed.

Dockerfile check passed. Built the dashboard, API and maintenance images
using the existing BuildKit pip_ca secret with the host CA bundle for
package downloads and local cache reuse. The default build could not trust
the environment's download proxy. No training CA was used for builds.
After an initial disk exhaustion, the standard dashboard image built and
ran as UID 10001 alongside Nginx UID 101. PostgreSQL initialization and
the maintenance migration to history succeeded separately.

Verified loopback HTTPS on 8443, both SANs, untrusted chain and wrong
hostname rejection, TLS 1.2 and 1.3, protocol alerts for TLS 1.0 and 1.1,
redirects and invalid hosts. Verified live renewal, rejection of an
unreadable version by nginx -t, automatic recovery and explicit rollback.
Chromium 156 rejected the CA in a clean home and passed the WSS and CSV
exercise with isolated NSS trust. Custom port 18443 and HTTP restoration
were exercised with the same Streamlit source and dependencies temporarily
mounted in a Python container while recovering build space. Default HTTPS
and the browser exercise were repeated with the standard dashboard image.

The constrained VFS workspace did not accommodate the complete simultaneous
stack. The full database integration, backup/restore, outage and recreation
sequence and hosted Docker CI remain unverified here. CI retains those
checks and adds the TLS stage to the existing test job. Developer CA
passphrase prompts were not exercised in the disposable automated run.

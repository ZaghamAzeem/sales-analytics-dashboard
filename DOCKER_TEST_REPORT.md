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

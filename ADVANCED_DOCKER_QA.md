# Sales Analytics Dashboard — advanced Docker QA

29 December 2026 UTC · Codex Cloud Linux · Python 3.12.14 · local Docker Engine

Reviewed the working tree of `feature/advanced-docker-ghcr` against live
`main`. HEAD and origin/main were both `b6af13c0351d4a358a29b8be27b945e56b26e863`.
All seven implementation files were uncommitted. The five tracked edits
were Dockerfile, Docker CI, README, Docker guide and Docker test report.
The environment example and publishing workflow were untracked. This report
is the only additional repository file created by the review.

**Hold publication.** Local application and Docker checks passed. The release
gate depends on external configuration, and one simulated failure allowed
a push attempt before private visibility was confirmed. No live publication
was attempted. Evidence below comes from working-tree review, local commands
and isolated simulations. Historical comparisons are identified separately.

## Failed tests

**High priority — ambiguous package visibility before push.**
In `.github/workflows/publish-image.yml` lines 179–221, simulate HTTP 404
for both package metadata queries and MANIFEST_UNKNOWN for the version.
With local curl and Docker stubs, the expected safe result was zero pushes
when privacy could not be established. The push marker was created before
the final visibility check failed. This is a simulated control gap, not
evidence of a public release. A new GHCR package defaults to private, but
a missing metadata response alone cannot establish that the package is new.
Separate an explicitly approved first publication from routine releases.
Require affirmative private visibility for subsequent pushes. Retry metadata
reads after creation and test missing access, delayed visibility and denial.

No pytest failures or skips. The first uv setup attempt failed on a
read-only cache. Moving the cache and disposable environment under /tmp
resolved it without dependency or source changes.

## Passed tests

All command groups below exited 0 unless described as negative tests.

| Area | Current evidence |
| --- | --- |
| Python | Installed requirements-dev.txt in isolation. `python -m pip check` passed. After warming Matplotlib, `python -m pytest -q` passed 42 tests in 15.58 s with 52 warnings. Tests cover CSV validation, calculations, targets, uploads, session settings, filters and exports. |
| Dockerfile | `docker build --check .` passed. `docker build -q -t sales-dashboard:2.0 .` reused local cache without a CA override. Image ID starts with 27b182e32dc9. The pinned slim base, scratch source stage, dependency-first ordering, separate dev requirements and BuildKit pip cache remain appropriate. |
| Runtime | A fresh loopback-only container reached healthy and HTTP 200 with body ok. Startup logs showed Streamlit on 8501. PID 1 effective UID was 10001. Container pip check passed. All 14 files under /app matched the allowlist by name. The container stopped with exit 0 and was removed. |
| Functionality | In-container Streamlit AppTest checked sample revenue 119,600, targets above and below filtered revenue, invalid-target recovery, settings and filters. CSV header and row count passed. UI, validation and processing sources are unchanged. |
| Configuration | Git ignored root and nested dotenv variants and Streamlit secrets. No dotenv files were tracked. A scratch COPY test using the actual .dockerignore and dummy inputs admitted only app.py. BusyBox with --env-file .env.example printed warning. No credentials are required. |
| Persistence | Two isolated BusyBox containers shared a unique named volume. After writer removal, the read-only reader matched the fictional row and SHA-256. A writer-only /tmp file was absent. Both containers and only the new volume were removed. This was a demonstration, with no dashboard data mounted. |
| Workflows | `actionlint .github/workflows/*.yml` passed. Bash syntax and local stable, malformed, prerelease and unprotected tag tests passed. Registry stubs rejected public visibility, denied lookup, conflicting image identity and failed pull. Matching and new versions under confirmed private visibility followed the expected paths. |
| Git | `git diff --check` passed for tracked edits. No staged changes. Include both new implementation files when reviewing the eventual commit. |

## Security concerns

- **Release gate, high priority.** The tag-only push filter excludes ordinary PRs.
  The jobs check protected stable tag creation, commit identity and main
  ancestry. Branch membership cannot establish review. A protected tag can
  match a rule that does not restrict its creation. Line 130 references
  ghcr-production. GitHub can create a missing environment without reviewer
  protections. Verify main review rules, restricted tag creation and deletion,
  environment reviewers, self-review restrictions and bypass rights before use.
- **Image access, medium priority.** Lines 117–123 upload the entire tested
  image for one day before environment approval. Repository readers with
  artifact access can download it independently of GHCR permissions. Check
  that this audience is authorized. Avoid this transfer if it is broader
  than the intended image audience.
- Docker CI uses contents read and loads locally without registry login.
  Publishing defaults to no permissions, gives verification contents read
  and grants only packages write to the writer. The writer does not check out
  code. Actions use full SHA pins. The tested image ID and archive checksum
  cross jobs. The workflow checks digest retrieval and tag identity after push.
  Concurrency only serializes this workflow, so restrict other package writers.
- Source review and filename-only pattern checks for common GitHub/AWS keys,
  private keys and literal passwords found no hardcoded credentials. GitHub
  token references are runtime expressions. No comprehensive history, image
  layer secret scan or CVE assessment was performed.

## Performance concerns

Docker inspect reported 671,458,413 bytes, unchanged from the documented
baseline. HTTP readiness took 39.93 s including container creation, within
the 90 s CI allowance. The four-row sample is a functional check only.
Earlier Docker test records show 99.55 to 79.14 s without layer reuse and
1.352 to 1.077 s on unchanged rebuilds. These were single observations.
No repeatable speedup or size reduction is established. The earlier
no-compile experiment traded size for slower imports. Retaining compiled
dependencies is reasonable.

## Untested functionality

No GitHub-hosted jobs, live protection settings, tag pushes, environment
approvals, cross-runner artifact transfer, Actions cache persistence, registry
authentication, GHCR access, actual visibility, publication, digest pull or
rollback were exercised. The earlier successful hosted CI predates these edits.
No new archive round trip, cold build, browser download, interactive upload,
concurrent-session load test, bind mount test or alternate platform run.
The volume and registry simulation harnesses were temporary local checks.

## Remaining limitations

The two workflows run Python tests on the host. Their container checks
cover server health, UID and dependency consistency. A missing runtime module
could leave the server healthy while breaking the dashboard. Direct Python
versions are pinned, but transitive resolutions can drift. Deprecation
warnings remain, including Matplotlib use of NumPy date APIs.

## Recommended improvements

1. Resolve the visibility failure and verify release controls and artifact
   audience before authorizing a tag. Repeat the negative tests with zero
   push attempts on ambiguous routine releases.
2. Run Docker CI on a PR after push approval. Add a packaged sample-data
   smoke test or file inventory check. Confirm a second hosted run reuses layers.
3. After separate release authorization, verify the private package and
   retrieve the recorded digest on a clean runner. Test denial for an
   unauthorized reader. Track dependency warnings and repeat comparative
   benchmarks before making performance claims.

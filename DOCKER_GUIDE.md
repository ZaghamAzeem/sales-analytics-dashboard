# Run Sales Analytics Dashboard 2.1.0 with Docker

An **image** packages Python, the dashboard and its fictional sample. A
**container** runs a copy of that image. You can stop the container and
keep the image for next time.

## Docker Compose

[PostgreSQL setup](docs/POSTGRESQL_GUIDE.md) covers credentials, the private database network and the persistent volume.

Start Docker and open a terminal in the repository root. With a current
Compose v2 plugin, run the following commands.

**Existing Lecture 7 volume?** Follow the [upgrade procedure](docs/POSTGRESQL_GUIDE.md#upgrade-an-existing-volume) before running the fresh installation commands below.

```sh
docker compose version
python3 scripts/setup_secrets.py
docker compose up -d --wait db
docker compose run --rm --build migrate
docker compose config --quiet
docker compose up --build --wait
docker compose ps
```

The dashboard runs in the background. Open http://127.0.0.1:8080 once
Compose reports it healthy. If that port is busy, choose a free port
before starting. In Bash or Zsh, run `export NGINX_PORT=9090`
and repeat the commands above. Open http://127.0.0.1:9090 instead.
Use `unset NGINX_PORT` after shutdown to restore the default.

- `services` lists the containers Compose manages. Use `docker compose logs api dashboard`
  for the application services. The dashboard waits for the API image health check
  (`GET /health`) via `condition: service_healthy`. Docker resolves `api`
  on the internal application network. Port 8000 has no host mapping.
- Compose sets `SALES_API_URL=http://api:8000` inside Streamlit.
  After startup, stop the API with `docker compose stop api` and change
  a target to see the local calculation warning. Run `docker compose start api`
  and change the target once the API is healthy to resume remote calculations.
- `build: .` uses the directory containing `compose.yaml` as the build
  context and its existing Dockerfile. The image supplies the Streamlit
  command, non-root user (UID 10001) and health check used by `--wait`.
- `ports` maps `127.0.0.1:${NGINX_PORT:-8080}:8080` in host IP,
  host port, container port order. The host port defaults to 8080 when
  the variable is unset or empty. Streamlit always listens on 8501 inside.

Use `docker compose restart dashboard` to restart the app. Restarting
clears in-memory sessions. Streamlit needs no upload volume or database credentials.
Run `docker compose down` to remove all containers and project networks while retaining the database volume.

### Reverse proxy checks

Use Docker Engine 28 or newer for loopback isolation. Keep this HTTP-only
training stack on a trusted host. The former DASHBOARD_PORT setting has
been replaced by NGINX_PORT. Standalone Streamlit still uses port 8501.

- Run `docker compose exec nginx nginx -t` to validate the mounted configuration.
  UID 101 needs read access to nginx/nginx.conf. The file contains no secrets.
- Check `curl -fsS http://127.0.0.1:8080/nginx-health` for Nginx and
  `curl -fsS http://127.0.0.1:8080/_stcore/health` for Streamlit. Both should
  return `ok`. Substitute your selected port. Compose health requires both.
- For persistent 502 responses check `docker compose ps` and the frontend
  network. Refresh after dashboard replacement and upload the CSV again.
  For 413 responses check the 11 MiB HTTP limit. Streamlit 1.50 in Linux Chromium accepts
  10,000,000 bytes. Python validation allows up to 10 MiB (10,485,760 bytes).
- `docker compose logs --tail=50 nginx` shows status, upstream status,
  response size and timing. Raw HTTP error messages can expose request
  details and are suppressed. Startup and process diagnostics go to stderr.
  Local logs rotate across three 5 MiB files.
- When upgrading Nginx, verify the official stable Alpine tag and manifest
  digest together. Recheck UID, configuration, browser uploads, WebSockets
  and replacement recovery before accepting an update.

The local images remain available for reuse.

The numbered steps below cover running the same app with plain Docker.

## 1. Check your setup

Start Docker Desktop in Linux container mode or a recent Docker Engine
with BuildKit. Open a terminal in the repository root. Run `docker version`.
If the Server section is missing, check that Docker is running and that
your account can use it. You can skip local Python setup.

## 2. Build once

```bash
docker build -t sales-dashboard:2.1.0 .
docker image ls sales-dashboard:2.1.0
```

The final dot selects the current folder. The tag after `-t` gives the
image a name and version. The first build downloads Python and packages.
Later builds can reuse unchanged steps marked `CACHED`.

## 3. Start a private session

```bash
docker run -d --rm --name sales-dashboard -p 127.0.0.1:8501:8501 sales-dashboard:2.1.0
```

- `-d` runs the app in the background and prints a container ID.
- `--rm` removes the container when it stops.
- `--name` gives you a short name for logs and shutdown.
- `-p` connects host address 127.0.0.1 and port 8501 to container port 8501.
  Keep the address in the command because the dashboard has no login.

Open http://127.0.0.1:8501 on the computer running Docker. If Docker is
remote, use the browser on that host. Select **Load sample data**, then
enter 100000 as the revenue target and press Enter. The four sample rows
should yield PKR 119,600 and 119.60% achievement. Try 150000 to see a
PKR 30,400 shortfall. Use **Download CSV** to save the filtered records.

## 4. Check startup

```bash
docker ps
docker port sales-dashboard
docker logs --tail 50 sales-dashboard
docker inspect --format '{{.State.Health.Status}}' sales-dashboard
docker exec sales-dashboard id
```

Look for `healthy`, host address `127.0.0.1:8501` and user `dashboard`
(UID 10001). The logs show the address inside the container. The browser
uses the host address. Open http://127.0.0.1:8501/_stcore/health to check
for `ok`. A healthy server can still have calculation bugs, so check the sample too.

## 5. Stop or update

Save any exports and inspect logs before running `docker stop sales-dashboard`.
Check `docker ps` to confirm the app stopped. Starting again creates a fresh
session. To use edited code, build again and replace the running container
by stopping it and repeating step 3.

## Optional runtime settings

After building the image, start a dashboard with warning-level Streamlit logs.
Put `-e` before the image name. Stop the foreground session with Ctrl+C.

```sh
docker run --rm -p 127.0.0.1:8501:8501 -e STREAMLIT_LOGGER_LEVEL=warning sales-dashboard:2.1.0
```

To check just that value without starting the dashboard, run
`docker run --rm -e STREAMLIT_LOGGER_LEVEL=warning sales-dashboard:2.1.0 printenv STREAMLIT_LOGGER_LEVEL`.
It prints `warning`. The setting lasts for this container only. It leaves
the image, sales calculations and sidebar preferences unchanged.

For repeated use, copy [.env.example](.env.example) to `.env` if you have
no existing local file. Replace `-e STREAMLIT_LOGGER_LEVEL=warning` above
with `--env-file .env`. Docker reads the file on the host at startup.
Recreate the container to apply changes. Use only non-sensitive settings.
Command history and container inspection can expose values. Keep credentials
out of the template, command line, environment files and build context.

## Troubleshooting

- **Name in use** — Check `docker ps -a`. Reuse a running dashboard or
  choose a different name for a second instance.
- **Port busy** — Use `-p 127.0.0.1:8502:8501` and open http://127.0.0.1:8502.
- **App exits immediately** — Omit `-d` to see startup errors in the terminal.
- **Disk full** — Check `docker system df`. The vfs driver can use several
  times the image size during builds. Avoid deleting unrelated images or caches.

If your network uses a custom certificate authority and pip reports a certificate
verification error, use your trusted CA bundle during the build. This Linux
example works in the development workspace.

```bash
docker build --secret id=pip_ca,src=/etc/ssl/certs/ca-certificates.crt -t sales-dashboard:2.1.0 .
```

### Protecting local files

`.gitignore` controls which untracked files Git normally offers to add.
`.dockerignore` controls which local files Docker can use during the build.
Add new runtime files by name to both `.dockerignore` and the Dockerfile.
Review their contents before building. Keep credentials out of source and
configuration, and never replace `data/sales.csv` with private records.

### How the Dockerfile works

1. `FROM scratch AS source` creates an empty staging area. Its `COPY` instructions select each required application file by name. The second `FROM` starts with the official slim Python 3.12.14 image, matching the tested interpreter.
2. `WORKDIR` creates and selects `/app` as the folder for the application.
3. `ENV` selects Matplotlib's Agg renderer for charts without a display, prevents Python from writing bytecode files and sends logs to the terminal immediately.
4. The first `RUN` creates a regular user named `dashboard` with a home directory for settings and caches. It disables shell login for that account.
5. The `--chmod` flags set permissions on image copies only. The app can read files and enter directories, while only the owner can edit them. The first runtime `COPY` brings in only the runtime dependency list. Docker can reuse the installed packages when only application code changes.
6. The second `RUN` installs those packages with pip. BuildKit keeps its download cache outside the image. The optional secret mount makes the trusted CA bundle available only during this step.
7. The final `COPY` adds the startup script, dashboard modules, Streamlit settings and fictional retail CSV in the locations the app expects. `.dockerignore` limits what Docker receives, excluding local environments, credentials, tests and unrelated data.
8. `USER` runs the server and health check as the regular account instead of root.
9. `EXPOSE` documents port 8501. The run command's `-p` publishes it only on the host's loopback address.
10. `HEALTHCHECK` uses Python to contact Streamlit's health endpoint inside the container every 30 seconds. It allows 15 seconds for startup and up to 5 seconds per check. Three consecutive failures after startup mark the container unhealthy. This checks server availability. Use the sample above to check the calculations.
11. `CMD` launches Streamlit without opening a browser. Listening on `0.0.0.0:8501` inside the container lets Docker forward requests from the host.

## Build cache and base image updates

Keep the same BuildKit builder to reuse pip downloads when requirements change.
An application-only edit should leave the dependency layer marked `CACHED`.
Use `docker build --progress=plain -t sales-dashboard:2.1.0 .` to inspect reuse.
`--no-cache` skips layer reuse but can still read mounted pip downloads.
Use a fresh builder for a fully cold comparison.

The Python tag identifies the tested version. The digest pins the multi-platform
image index. Each month and after security advisories, check the official image
with `docker buildx imagetools inspect python:3.12.14-slim`. Review changes to
the top-level digest, update the Dockerfile in a pull request and repeat the
regression suite, build checks and container checks before merging. Review
Python patch upgrades separately. The digest covers the base image only.
Transitive Python package versions can still change on a fresh install.

## Docker CI

Buildx imports and exports layers through the GitHub Actions cache under
`sales-dashboard`. The cache follows GitHub branch access rules and may be
evicted. The pip cache mount stays on its builder. The workflow loads the
result locally for the container checks without pushing it to a registry.

The Ubuntu runner checks Docker, runs the Python tests, checks the Dockerfile
and builds the local image `sales-dashboard:ci`. Docker maps container port
8501 to a free port on the runner's loopback interface to avoid collisions.

If a run fails, open **Actions → Docker CI**, select the run and expand the
first failing step. For startup failures, check **Display recent container logs**
for error and warning counts. The job allows 90 seconds for Docker health, then expects
HTTP 200 and `ok` from `/_stcore/health`. A healthy server alone does not test
dashboard calculations. The Python suite covers those separately.

The job checks that the main process runs as UID 10001 and that installed
packages are compatible. It removes the standalone container named for the run and attempt
even after failures. No registry login or cloud credentials are needed.
The required `test` job uses only `contents: read`. It validates Compose,
builds both application images and starts Nginx, dashboard and API in a project named for the workflow run
and attempt. Docker assigns an available loopback port with `NGINX_PORT=0`.
CI waits up to 120 seconds for health, checks Streamlit over HTTP, verifies
both PID 1 effective UIDs and dependencies, and rejects any API host binding.

CI streams `tests/compose_probe.py` into the dashboard container. The probe
connects directly to `api:8000`, checks health and exact calculations and
expects HTTP 422 for three invalid inputs. Streamlit AppTest uses the fictional
sample and counts real remote and local calls. Each phase starts a fresh
AppTest session. Stopping the API must produce a local calculation warning.
After restart the remote result must return and the warning must disappear.

To repeat just the original two-service checks locally in a POSIX shell with Docker running, use a
dedicated project. The exit trap removes its containers and network.

```sh
(
  set -e
  python3 scripts/setup_secrets.py
  export COMPOSE_PROJECT_NAME="dashboard-check-$$" NGINX_PORT=0
  trap 'docker compose down --timeout 15 --remove-orphans' EXIT
  docker compose up -d --build --wait --wait-timeout 120 api dashboard nginx
  docker compose exec -T dashboard python - online < tests/compose_probe.py
  docker compose stop api
  docker compose exec -T dashboard python - offline < tests/compose_probe.py
  docker compose up -d --no-build --wait --wait-timeout 120 api dashboard
  docker compose exec -T dashboard python - recovered < tests/compose_probe.py
)
```

CI then starts `db` and runs the [database checks](docs/POSTGRESQL_GUIDE.md#docker-ci).
On failure, `tests/sanitize_logs.awk` converts the last 100 lines from each service
to fixed labels and counts, including PostgreSQL readiness and fatal errors.
No raw service output is uploaded.

Cleanup runs even after a failed probe. The Compose teardown retries once
and leaves volumes intact. The cleanup script removes just the database
volume matching the run ID, attempt, project label and logical volume label.
A separate step removes the two generated credential files. A failed isolation
check skips cleanup to protect existing resources. Hosted runner disposal
covers hard termination before cleanup can run.

## Private GHCR releases

### One-time setup

1. Open **Settings → Rules → Rulesets**. Keep the main PR rule and require
   the Docker CI `test` check. For a solo project, use zero mandatory peer
   approvals until a second reviewer is available. Review any bypass rights.
2. Click **New ruleset → New tag ruleset**. Name it `protect-release-tags`,
   choose **Active**, then **Add target → Include by pattern** and enter
   `v*`. Enable **Restrict updates** and **Restrict deletions**. Save.
   Limit write access to the trusted owner. If adding collaborators, restrict
   creation separately to authorized maintainers. A tag uses its own workflow.
3. Go to [Settings → Environments](https://github.com/ZaghamAzeem/sales-analytics-dashboard/settings/environments).
   Click **New environment**, enter `ghcr-production`, then **Configure
   environment**. Select it directly if it already exists.
4. Under **Deployment branches and tags**, choose **Selected branches and tags**.
   Click **Add deployment branch or tag rule**, select **Tag**, enter `v*`
   and save. Do not add a branch rule.
5. Under **Deployment protection rules**, enable **Required reviewers** if
   available. Select the owner for solo confirmation and leave **Prevent
   self-review** off for that setup. Click **Save protection rules**. If you
   cannot select yourself, use the explicit approval variables below. With
   a second reviewer, enable independent review and prevent self-review.
6. In **Settings → Actions → General**, allow the pinned GitHub and Docker
   actions. Keep default token permissions read-only. Only the gated job
   requests packages write. GitHub supplies GITHUB_TOKEN automatically.

### Authorize a release only after approval

1. Merge the reviewed workflow, wait for main Docker CI, fetch main and
   verify the reviewed SHA with `git rev-parse origin/main`. Confirm the
   intended tag is unused and points at that commit before any push.
   The old local v2.1.0 predates these safeguards. Do not push it.
2. Check the owner's Packages page for the exact container name and version.
   If it exists, confirm **Private** and grant this repository Actions write
   access. Never authorize creation to work around an access error.
3. In **Settings → Environments → ghcr-production → Environment variables**,
   choose **Add variable**, enter `GHCR_APPROVED_SHA` and the full 40-character
   approved main SHA, then **Add variable**. Do not define either variable at
   repository or organization level because Actions can fall back to them.
4. **First publication only**, after confirming absence and authorizing creation,
   add `GHCR_FIRST_PUBLISH_TAG` with the exact tag including the v (for example
   `v2.1.0`). Leave it unset for every later release. No wildcard is accepted.
5. Only after separate tag-push approval, monitor **Actions → Publish private
   dashboard image**. If prompted use **Review deployments**, check the tag
   and SHA, select **ghcr-production** and approve the publishing job.
6. After any attempt, clear both variables with the delete controls in the
   environment. They are reusable until removed. Check **Packages** for
   the private badge and compare the digest with the run summary and
   `release.txt`. On failure inspect the package before retrying. A push
   may have succeeded even if verification failed.

### What the workflow checks

The runner builds once and tests by ID before login. Only an approved first
tag with two matching package-missing responses and an authenticated GHCR
missing-manifest or missing-repository response permits creation. GitHub
defaults new packages to private. For existing packages a matching version
is verified without overwriting it. A conflict or uncertain visibility stops
the job. It checks privacy after push, retrying only initial metadata delays
up to five reads five seconds apart. It pulls by digest and compares image
identity and version. No step changes package visibility.

For rollback, use an already authorized Docker client and the previous
verified digest from its release record. Replace the placeholder below.
Recreate the service using that reference and its original runtime settings,
then verify health and the dashboard before routing traffic.

```sh
image=ghcr.io/zaghamazeem/sales-analytics-dashboard
docker pull "$image@sha256:<previous-verified-digest>"
```

## Optional revenue API

Build and run the standalone backend using the [README instructions](README.md#revenue-target-api-optional).
Standalone Streamlit runs independently when `SALES_API_URL` is unset.
Keep the host binding on loopback. Uvicorn listens on all container interfaces
on port 8000 as UID 10001. Docker probes `GET /health`.

Keep `Dockerfile.api.dockerignore` synchronized with the explicit paths in
`Dockerfile.api`. BuildKit mounts the dependency list and pip cache during
installation. If the build needs the host's trusted CA bundle, use
`docker build --secret id=pip_ca,src=/etc/ssl/certs/ca-certificates.crt -f Dockerfile.api -t sales-api:lecture6 .`.

## Optional HTTPS

See [Local HTTPS](docs/HTTPS_GUIDE.md) for setup, isolated browser trust,
rotation, rollback and switching back to HTTP. Keep the same Compose project
and database volume in both modes.

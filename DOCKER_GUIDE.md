# Run Sales Analytics Dashboard 2.0 with Docker

An **image** packages Python, the dashboard and its fictional sample. A
**container** runs a copy of that image. You can stop the container and
keep the image for next time.

## 1. Check your setup

Start Docker Desktop in Linux container mode or a recent Docker Engine
with BuildKit. Open a terminal in the repository root. Run `docker version`.
If the Server section is missing, check that Docker is running and that
your account can use it. You can skip local Python setup.

## 2. Build once

```bash
docker build -t sales-dashboard:2.0 .
docker image ls sales-dashboard:2.0
```

The final dot selects the current folder. The tag after `-t` gives the
image a name and version. The first build downloads Python and packages.
Later builds can reuse unchanged steps marked `CACHED`.

## 3. Start a private session

```bash
docker run -d --rm --name sales-dashboard -p 127.0.0.1:8501:8501 sales-dashboard:2.0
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
docker run --rm -p 127.0.0.1:8501:8501 -e STREAMLIT_LOGGER_LEVEL=warning sales-dashboard:2.0
```

To check just that value without starting the dashboard, run
`docker run --rm -e STREAMLIT_LOGGER_LEVEL=warning sales-dashboard:2.0 printenv STREAMLIT_LOGGER_LEVEL`.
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
docker build --secret id=pip_ca,src=/etc/ssl/certs/ca-certificates.crt -t sales-dashboard:2.0 .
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
Use `docker build --progress=plain -t sales-dashboard:2.0 .` to inspect reuse.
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
for Streamlit errors. The job allows 90 seconds for Docker health, then expects
HTTP 200 and `ok` from `/_stcore/health`. A healthy server alone does not test
dashboard calculations. The Python suite covers those separately.

The job checks that the main process runs as UID 10001 and that installed
packages are compatible. It attempts to remove only `sales-dashboard-ci`
even after failures. No registry login or cloud credentials are needed.

## Private GHCR releases

Before enabling releases, protect main with required review and restrict
creation, updates and deletion of v* tags to trusted release maintainers.
Only authorize tags on reviewed commits containing the reviewed workflow.
A tag runs the workflow from its own commit. Ancestry alone cannot prove review.

Configure the **ghcr-production** environment in GitHub Settings before
creating any release tag. Restrict deployments to version tags, require
independent reviewers and prevent self-review where available. The workflow
references this environment but GitHub can create an unprotected environment
if it is missing. If reviewer protection is unavailable, withhold tag creation
until an authorized maintainer has explicitly approved the release.

Keep package visibility private and limit package writes to this repository.
Allow the repository's Actions token access to the package if it already
exists. GHCR creates new packages private by default. The workflow checks
visibility before and after publishing and never requests a visibility change.
Restrict other writers because the registry lookup and push are separate
operations. A missing package can also indicate that the token lacks access.

1. After approval, a maintainer creates a protected stable tag such as
   `v2.1.0` on the intended main commit. Branches, PRs, tag updates and
   prerelease versions cannot publish through this workflow.
2. The read-only job checks ancestry and tests one Linux AMD64 image.
   It exports the tested ID as a checksummed archive retained for one day.
   Approve the environment within that window or rerun the full workflow.
3. The package writer checks the archive and ID before signing in with
   the automatic GitHub token. It rejects conflicting versions. For an
   identical existing image it skips the push and repeats verification.
4. The job summary records the registry digest. The job pulls that digest,
   checks the image ID and resolves the version again. Save the successful
   release.txt artifact with the release record. A failure after push can
   leave a version in GHCR. Inspect it before retrying. Never move a tag.

For rollback, use an already authorized Docker client and the previous
verified digest from its release record. Replace the placeholder below.
Recreate the service using that reference and its original runtime settings,
then verify health and the dashboard before routing traffic.

```sh
image=ghcr.io/zaghamazeem/sales-analytics-dashboard
docker pull "$image@sha256:<previous-verified-digest>"
```

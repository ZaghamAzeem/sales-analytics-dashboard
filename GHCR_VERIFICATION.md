# Read-only verification of Sales Analytics Dashboard v2.1.0

## Run after review and merge

1. Open **Actions → Verify private GHCR image v2.1.0 → Run workflow**.
2. Choose **main** and click **Run workflow**. There are no inputs or personal
   tokens. The repository must have Actions read access to the private package.
3. Check the run summary and individual steps. A failed or skipped check
   leaves verification incomplete. A package API denial is inconclusive.
   Keep the run URL and conclusion as evidence. No image archive is uploaded.

The manual workflow grants only contents read and packages read. It checks
the annotated tag and package privacy, requests anonymous access (including
the public token flow), and uses the automatic token to resolve version
2.1.0 and pull by pinned digest. It checks the raw manifest hash, config
descriptor, Docker identity and OCI labels. Docker engines may report the
manifest or config digest as the local image ID. Both are independently pinned.
It inspects saved layers without extraction and starts the verified image
on a temporary loopback port with capabilities dropped and no new privileges.
It checks Docker health, HTTP 200 and ok, effective UID 10001 and pip consistency.
Only the test container is removed. The ephemeral runner retains no artifacts.

## Evidence and incident

[Original job 162672325014](https://github.com/ZaghamAzeem/sales-analytics-dashboard/actions/runs/52573621407/job/162672325014)
recorded the following values. Pinning these avoids requesting Actions log
permissions or relying on future log retention.

- Source commit `0d5493f8454dea979cbf57830c9d829bc8df1361`
- Build manifest, TESTED_ID and GHCR push digest `sha256:b63c2e798f74097d66b0e4e0e2a9f1142f327825edc6cee8b4cfed922219151a`
- Build configuration `sha256:8391928e793b38494f5e627a8e3f6860d7587877e8595b4c77c08de4a958af24`

The original push succeeded before the package metadata assertion failed.
The owner observed public visibility and changed it to private. The assertion
checked name, type and visibility together. The logs do not establish why
the package was public. The release job skipped retrieval and metadata export.
A later successful check cannot rule out prior access.

## Implementation verification and limits

The anonymous probe passed against GHCR. Local actionlint passed and pytest
reported 49 passes with 52 warnings. Startup, health, UID, dependencies and
layer scanning passed on the previously available local 2.0 fixture. Its nine
layers contained 14 matching application files. The included Tornado test
key matched the [upstream public fixture](https://github.com/tornadoweb/tornado/blob/v6.6.2/tornado/test/test.key).
A different key at that path fails. These are fixture results only.

The audit checks sensitive names, selected credential patterns, configuration
and historical layer entries, including overwritten files. It cannot establish
absence of arbitrary credentials, personal data or nested archive contents.
It does not assess dependency vulnerabilities. The private release still
requires a successful manual run. Local GitHub package API access returned 403.
No registry write, release rerun, tag update or cloud deployment is involved.

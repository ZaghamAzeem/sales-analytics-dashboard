# Local HTTPS and certificate management

Use this lab on Linux with Docker Compose v2, OpenSSL 3 and Python 3.12.
Run commands from the repo root as your regular user. Start from the
[existing Compose setup](../DOCKER_GUIDE.md) including its normal database
initialization and migration steps. Keep the same shell, project name,
database credentials and volume. Plain `docker compose` still uses HTTP.

## 1. Issue certificates

Choose a new private directory on a local filesystem with POSIX permissions.
Never use a shared or synced folder, repository, build context or symlink.
Keep this variable exported for both the issuer and Compose.

```bash
export LOCAL_PKI="$HOME/.local/share/sales-analytics-dashboard/pki"
export TLS_GID="$(id -g)"
export NGINX_HTTPS_PORT=8443
python scripts/local_https.py init
python scripts/local_https.py verify
python scripts/local_https.py inspect
```

Choose a strong CA passphrase at the OpenSSL prompts and store it securely.
You will need it again when signing. Init requires a nonexistent directory.
For subsequent sessions export the same variables and skip init. A lost
passphrase or interrupted init requires recovery from a secure backup or a
new CA in a fresh directory with new client trust. Never overwrite a live CA.
The `--disposable` option creates an unencrypted CA for temporary tests only.

The RSA 4096 CA lasts 365 days and may sign leaves only. A separate RSA
3072 server key and CSR produce a SHA-256 signed 90-day server certificate
with serverAuth and SANs DNS localhost and IP 127.0.0.1. The tool refuses
issuance with less than 91 days of CA validity. The CA key stays under
`ca/` with mode 0600. The root directory is 0700. The server tree under
`nginx/` uses directories 0750 and server keys 0640, unencrypted so Nginx
can reload unattended. Only this subtree is visible in the container.
Keep the parent private even when your primary group is shared.

## 2. Enable HTTPS

```bash
tlscompose() { docker compose -f compose.yaml -f compose.https.yaml "$@"; }
tlscompose config --quiet
tlscompose up -d --wait --no-deps nginx
tlscompose exec -T nginx nginx -t -c /tmp/nginx.conf
tlscompose port nginx 8443
```

The command assumes the dashboard is already healthy. Only Nginx is
recreated. A mode switch disconnects existing browser sessions, so save
exports first. Use a free high port such as 18443 if 8443 is occupied.
Export the port before starting and recreate Nginx after changing it.
Keep it distinct from NGINX_PORT (default 8080). Never publish an internal
service. Both published ports must show 127.0.0.1.

On rootful Docker the numeric TLS_GID should match the group of the key.
With rootless Docker, check the group **inside** the container namespace.
If the host user's group maps to container group 0, prefer an explicitly
mapped unprivileged group or a narrow file ACL for the mapped Nginx UID.
Do not run Nginx as root or expose the private key to all users.

```bash
tlscompose run --rm --no-deps --entrypoint sh nginx -ec '
  id
  ls -ldn /etc/nginx/tls
  test -r /etc/nginx/tls/current/server.key'
```

If public configuration files are unreadable after a restrictive checkout,
grant read permission to the public files only with `chmod 644 nginx/*.inc
nginx/nginx.conf nginx/https.conf.template`. Docker Desktop file sharing
and user namespace mappings can differ. Verify access before proceeding.

## 3. Establish trust for one client

```bash
CA="$LOCAL_PKI/ca/ca.crt"
curl --fail --cacert "$CA" "https://localhost:$NGINX_HTTPS_PORT/_stcore/health"
curl --fail --cacert "$CA" "https://127.0.0.1:$NGINX_HTTPS_PORT/nginx-health"
curl -I "http://$(tlscompose port nginx 8080)/reports?year=2026&region=North"
openssl x509 -in "$LOCAL_PKI/nginx/current/server.crt" -noout -ext subjectAltName
openssl verify -CAfile "$CA" -purpose sslserver -verify_hostname localhost "$LOCAL_PKI/nginx/current/server.crt"
openssl verify -CAfile "$CA" -purpose sslserver -verify_ip 127.0.0.1 "$LOCAL_PKI/nginx/current/server.crt"
```

Expect two ok responses and a 308 preserving the path and query. Always
start sensitive operations on HTTPS. Redirecting cannot protect an initial
HTTP submission. The container health check uses container-only loopback
8081 to avoid redirects. A healthy status alone does not prove TLS works.

Run the browser exercise in a test session with fictional data. Install
Chromium or Chrome and the Linux NSS tools package `libnss3-tools`.
Use a Python environment with Playwright as in Docker CI.

```bash
python -m pip install playwright==1.55.0
export CHROMIUM_PATH="$(command -v google-chrome || command -v chromium)"
python tests/https_probe.py "$(tlscompose port nginx 8080)" "$(tlscompose port nginx 8443)"
python tests/nginx_browser_probe.py "localhost:$NGINX_HTTPS_PORT" "$CA"
```

The real browser first rejects the untrusted certificate. A fresh Chromium
process uses temporary HOME, XDG directories and NSS trust with only the
public test CA added. The test checks WSS, CSV limits, upload and download.
For interactive use create a disposable Firefox profile via its profile
manager, import only ca/ca.crt under Authorities for website identification,
open the HTTPS URL, then remove that test profile. Never import the private
key, install a system trust root, accept browser warnings or bypass checks.
A trusted test CA could impersonate other sites. Use the profile only here.

## 4. Inspect, renew and recover

```bash
python scripts/local_https.py inspect
openssl x509 -in "$LOCAL_PKI/nginx/current/server.crt" -noout -checkend 2592000
python scripts/local_https.py renew
python scripts/local_https.py verify
python scripts/local_https.py inspect
```

Inspect shows issuer, dates, serial and SHA-256 fingerprints and warns at
30 days. The OpenSSL check exits nonzero inside that window. Check CA
lifetime before each renewal. Plan a new root before the issuance cutoff.
Use a new directory, change isolated trust and recreate Nginx for CA changes.

Renew requires a running HTTPS stack. It locks the PKI, generates a new
version and verifies the chain, both SANs, key match and permissions.
A relative symlink switches atomically within the read-only directory
mount. The tool runs nginx -t before a graceful reload and checks the
exact served certificate and upstream health on a new trusted connection.
Old workers may drain existing WebSockets. If activation fails it restores
the old link and repeats validation, reload and checks. If recovery also
fails, inspect the errors, container status and permissions before retrying.
An expired old certificate cannot restore trusted service.

To revert a completed replacement while the prior leaf is still valid:

```bash
python scripts/local_https.py rollback
python scripts/local_https.py inspect
```

The previous link now points to the displaced version. After confirming
stability, retire obsolete version directories securely. Keep current and
previous intact. Retained server keys remain readable to Nginx. If a key
is compromised, retire it and replace affected trust instead of rolling back.
For an interrupted operation check link targets and compare the served
fingerprint with inspect before further changes.

## 5. Restore HTTP

```bash
docker compose up -d --wait --no-deps nginx
docker compose port nginx 8080
```

Open the HTTP URL in a fresh profile if the browser cached a 308. No
database reset, volume deletion, schema change or image publication is
needed. For a 502 check dashboard health and Docker DNS. For trust failures
check the clock, the CA fingerprint, SANs and the port. For WSS failures
check the browser network panel for a 101 on /_stcore/stream and the
original Origin header. Keep CORS and XSRF protections enabled.

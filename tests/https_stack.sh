#!/usr/bin/env bash
# Run after the HTTP checks in the isolated Docker CI project.
set -euo pipefail
[[ ${COMPOSE_PROJECT_NAME:?} =~ ^dashboard-ci-[0-9]+-[0-9]+$ ]]
scratch=$(mktemp -d "${RUNNER_TEMP:?}/https.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
export LOCAL_PKI="$scratch/pki"
TLS_GID=$(id -g)
export TLS_GID
CHROMIUM_PATH=$(command -v google-chrome || command -v chromium)
export CHROMIUM_PATH
NGINX_HTTPS_PORT=$(python -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
export NGINX_HTTPS_PORT
tls() { docker compose -f compose.yaml -f compose.https.yaml "$@"; }
probe() { python tests/https_probe.py "$(tls port nginx 8080)" "$(tls port nginx 8443)"; }
services=$(docker compose ps -q api dashboard db | sort)
python scripts/local_https.py init --disposable
python scripts/local_https.py inspect
tls config --quiet
tls up -d --no-deps --no-build --wait --wait-timeout 120 nginx
tls exec -T nginx nginx -t -c /tmp/nginx.conf
[[ $(tls exec -T nginx id -u) == 101 ]]
docker inspect "$(tls ps -q nginx)" | python -c '
import json, os, sys
info = json.load(sys.stdin)[0]
assert info["HostConfig"]["ReadonlyRootfs"]
assert set(info["HostConfig"]["PortBindings"]) == {"8080/tcp", "8443/tcp"}
assert list(info["NetworkSettings"]["Networks"]) == [os.environ["COMPOSE_PROJECT_NAME"] + "_frontend"]
root = os.environ["LOCAL_PKI"]
assert [(m["Source"], m["RW"]) for m in info["Mounts"] if m["Source"].startswith(root)] == [(root + "/nginx", False)]
'
probe
original=$(readlink "$LOCAL_PKI/nginx/current")
python scripts/local_https.py renew
[[ $(readlink "$LOCAL_PKI/nginx/current") != "$original" ]]
probe
# A valid leaf inaccessible to UID 101 passes host checks but must fail nginx -t.
renewed=$(readlink "$LOCAL_PKI/nginx/current")
chmod 700 "$LOCAL_PKI/nginx/$original"
if python scripts/local_https.py rollback >"$scratch/expected-failure" 2>&1; then
    echo "Nginx accepted an inaccessible key" >&2
    exit 1
fi
grep -q 'configuration file /tmp/nginx.conf test failed' "$scratch/expected-failure"
[[ $(readlink "$LOCAL_PKI/nginx/current") == "$renewed" ]]
probe
chmod 750 "$LOCAL_PKI/nginx/$original"
python scripts/local_https.py rollback
[[ $(readlink "$LOCAL_PKI/nginx/current") == "$original" ]]
probe
python tests/nginx_browser_probe.py "localhost:$NGINX_HTTPS_PORT" "$LOCAL_PKI/ca/ca.crt"
docker compose up -d --no-deps --no-build --wait --wait-timeout 120 nginx
[[ $(docker compose ps -q api dashboard db | sort) == "$services" ]]
python tests/nginx_probe.py

#!/usr/bin/env bash
# Run before and after the first successful saves, exclusively in disposable CI.
set -euo pipefail
[[ ${COMPOSE_PROJECT_NAME:?} =~ ^dashboard-ci-[0-9]+-[0-9]+$ ]]
admin() {
    docker compose exec -T -u postgres db psql -X -v ON_ERROR_STOP=1 \
        -U dashboard_admin -d sales_dashboard -c "$1"
}
admin "ALTER TABLE dashboard.settings_history ADD CONSTRAINT simulated_failure CHECK (false) NOT VALID"
trap 'admin "ALTER TABLE dashboard.settings_history DROP CONSTRAINT simulated_failure"' EXIT
docker compose exec -T api python - <<'PY'
from http.client import HTTPConnection
import json


def call(path, payload=None):
    client = HTTPConnection("localhost", 8000, timeout=10)
    try:
        client.request("PUT" if payload else "GET", path, json.dumps(payload) if payload else None,
                       {"Content-Type": "application/json"})
        response = client.getresponse()
        return response.status, json.load(response)
    finally:
        client.close()


def snapshot():
    return call("/settings"), call("/settings/history")


before = snapshot()
assert before[0][0] in (200, 404) and before[1][0] == 200
assert call("/settings", {"company_name":"Rollback", "currency":"USD"}) == (
    503, {"detail":"Settings database unavailable"})
assert snapshot() == before
print("Rollback verified")
PY

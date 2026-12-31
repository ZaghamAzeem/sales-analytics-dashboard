#!/usr/bin/env bash
# Only use after the UI probe in a fresh, uniquely named CI project.
set -euo pipefail
[[ ${COMPOSE_PROJECT_NAME:?} =~ ^dashboard-ci-[0-9]+-[0-9]+$ ]]
volume="${COMPOSE_PROJECT_NAME}_postgres_data"
volume_identity() {
    docker volume inspect -f '{{.Name}} {{.CreatedAt}} {{index .Labels "com.docker.compose.project"}}' "$volume"
}
snapshot() {
    docker compose exec -T api python - <<'PY'
import json
from urllib.request import urlopen
with urlopen("http://localhost:8000/settings", timeout=10) as response:
    data = json.load(response)
assert data == dict(company_name="Fictional Retail", currency="EUR",
                    revenue_target="150000.75", updated_at=data["updated_at"])
assert data["updated_at"]
with urlopen("http://localhost:8000/settings/history", timeout=10) as response:
    history = json.load(response)
assert history[0]["saved_at"] == data["updated_at"]
print(json.dumps([data, history], sort_keys=True))
PY
}
check_stack() {
    for service in api db dashboard nginx; do
        id=$(docker compose ps -q "$service")
        [[ $(docker inspect -f '{{.State.Health.Status}}' "$id") == healthy ]]
        if [[ $service != nginx ]]; then
            ports=$(docker port "$id")
            [[ -z $ports ]]
        fi
    done
    [[ $(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}{{.Name}}{{end}}{{end}}' "$(docker compose ps -q db)") == "$volume" ]]
}
check_stack
identity=$(volume_identity)
[[ $identity == *" $COMPOSE_PROJECT_NAME" ]]
before=$(snapshot)
old=$(docker compose ps -q)
docker compose down --timeout 20
[[ $(volume_identity) == "$identity" ]]
for id in $old; do
    if docker container inspect "$id" >/dev/null 2>&1; then exit 1; fi
done
docker compose up -d --no-build --wait --wait-timeout 150
check_stack
[[ $(volume_identity) == "$identity" ]]
after=$(snapshot)
[[ $before == "$after" ]]
echo "All containers replaced. Volume, profile and timestamp unchanged."

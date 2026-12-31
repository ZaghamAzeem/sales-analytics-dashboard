#!/usr/bin/env bash
# Run only in the disposable CI project, before database tests.
set -euo pipefail
[[ ${COMPOSE_PROJECT_NAME:?} =~ ^dashboard-ci-[0-9]+-[0-9]+$ ]]
network="${COMPOSE_PROJECT_NAME}_frontend"
address=$(docker compose port nginx 8080)
proxy=$(docker compose ps -q nginx)
started=$(docker inspect -f '{{.State.StartedAt}}' "$proxy")
dashboard_ip() {
    docker inspect -f "{{(index .NetworkSettings.Networks \"$network\").IPAddress}}" "$(docker compose ps -q dashboard)"
}
old=$(dashboard_ip)
[[ -n $old ]]
docker compose stop dashboard
[[ $(curl -sS --max-time 8 -o /dev/null -w '%{http_code}' "http://$address/_stcore/health") =~ ^50[24]$ ]]
[[ $(curl -fsS --max-time 5 "http://$address/nginx-health") == ok ]]
docker compose up --wait --wait-timeout 120 --no-deps --no-build dashboard
curl -fsS --retry 6 --retry-delay 1 --max-time 5 "http://$address/_stcore/health" | grep -qx ok
docker compose rm -sf dashboard
# Occupy the old IP so Docker cannot accidentally mask stale DNS.
holder=$(docker run --rm -d --network "$network" --ip "$old" --user 101:101 \
    --cap-drop ALL --entrypoint sleep "$(docker inspect -f '{{.Image}}' "$proxy")" 240)
trap 'docker rm -f "$holder" >/dev/null' EXIT
[[ $(curl -fsS --max-time 5 "http://$address/nginx-health") == ok ]]
docker compose up --wait --wait-timeout 120 --no-deps --no-build dashboard
[[ $(dashboard_ip) != "$old" ]]
deadline=$((SECONDS + 30))
until [[ $(curl -fsS --max-time 3 "http://$address/_stcore/health") == ok ]]; do
    (( SECONDS < deadline )) || exit 1
    sleep 1
done
[[ $(docker compose ps -q nginx) == "$proxy" ]]
[[ $(docker inspect -f '{{.State.StartedAt}}' "$proxy") == "$started" ]]

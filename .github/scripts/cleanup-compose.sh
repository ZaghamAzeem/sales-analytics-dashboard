#!/usr/bin/env bash
# Called only after the fresh-project check, including on partial startup.
set -euo pipefail
project="dashboard-ci-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}"
[[ $project =~ ^dashboard-ci-[0-9]+-[0-9]+$ && ${COMPOSE_PROJECT_NAME:?} == "$project" ]] || exit 1
volume="${project}_postgres_data"

# Do not remove any volumes during stack teardown.
docker compose down --timeout 15 --remove-orphans || docker compose down --timeout 15 --remove-orphans
volumes=$(docker volume ls -q)
if grep -Fxq "$volume" <<< "$volumes"; then
    owner=$(docker volume inspect -f '{{index .Labels "com.docker.compose.project"}}' "$volume")
    key=$(docker volume inspect -f '{{index .Labels "com.docker.compose.volume"}}' "$volume")
    if [[ $owner != "$project" || $key != postgres_data ]]; then
        echo "Refusing to remove a volume with unexpected ownership." >&2
        exit 1
    fi
    docker volume rm "$volume"
fi

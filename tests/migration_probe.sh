#!/usr/bin/env bash
# Only in the isolated CI stack. Start a separate cluster outside PGDATA.
set -euo pipefail
[[ ${COMPOSE_PROJECT_NAME:?} =~ ^dashboard-ci-[0-9]+-[0-9]+$ ]]
postgres() { docker compose exec -T -u postgres db "$@"; }
cluster=$(postgres mktemp -d /tmp/lecture8.XXXXXXXX)
archive=$(mktemp)
trap 'rm -f "$archive"; postgres pg_ctl -D "$cluster" -m fast stop' EXIT
postgres initdb -D "$cluster" -U dashboard_admin --auth-local=trust --auth-host=scram-sha-256 \
  --pwfile=/run/secrets/db_admin_password >/dev/null
postgres sh -c 'echo "host sales_dashboard dashboard_admin all scram-sha-256" >> "$1/pg_hba.conf"' sh "$cluster"
postgres pg_ctl -D "$cluster" -l "$cluster/server.log" -o "-p 55432 -k $cluster -h '*'" start
sql() { postgres psql -X -v ON_ERROR_STOP=1 -h "$cluster" -p 55432 -U dashboard_admin -d "$1"; }
echo 'CREATE DATABASE sales_dashboard' | sql postgres
sql sales_dashboard < tests/lecture7.sql
docker compose run --rm --no-deps -T migrate python - < tests/migration_probe.py

# Restore into another empty database. Roles already exist at cluster scope.
postgres pg_dump -h "$cluster" -p 55432 -U dashboard_admin -Fc sales_dashboard > "$archive"
echo 'CREATE DATABASE recovered' | sql postgres
postgres pg_restore --exit-on-error -h "$cluster" -p 55432 -U dashboard_admin -d recovered < "$archive"
sql recovered <<'SQL'
DO $$
BEGIN
    IF (SELECT version_num FROM dashboard.alembic_version) IS DISTINCT FROM 'history'
       OR (SELECT count(*) FROM dashboard.settings_history) <> 1
       OR NOT EXISTS (SELECT FROM dashboard.settings_history h
          JOIN dashboard.dashboard_settings s ON s.id=h.settings_id
          WHERE h.saved_at=s.updated_at AND h.company_name=s.company_name
          AND h.currency=s.currency AND s.revenue_target=h.revenue_target
          AND h.revenue_target=999999999999999999.99 AND h.company_name='Training'
          AND h.currency='USD' AND h.saved_at='2025-01-01 10:00:00+00')
       OR has_table_privilege('dashboard_app','dashboard.settings_history','DELETE,UPDATE')
    THEN RAISE EXCEPTION 'Restore mismatch'; END IF;
END $$;
SET ROLE dashboard_app;
WITH saved AS (
    UPDATE dashboard.dashboard_settings SET currency='GBP' RETURNING *
)
INSERT INTO dashboard.settings_history(settings_id,company_name,currency,revenue_target,saved_at)
SELECT id,company_name,currency,revenue_target,updated_at FROM saved;
SQL

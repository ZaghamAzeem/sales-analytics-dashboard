#!/usr/bin/env bash
# Run against a newly initialized Compose test project.
set -euo pipefail
db=$(docker compose ps -q db)
ports=$(docker port "$db")
[[ -z $ports && $(docker inspect -f '{{.State.Health.Status}}' "$db") == healthy ]]
docker compose exec -T api sh -ec '
    test "$(id -u)" = 10001
    test "$PGUSER" = dashboard_app
    test -r "$DB_PASSWORD_FILE" && test -s "$DB_PASSWORD_FILE"
    test ! -e /run/secrets/db_admin_password
'
docker compose exec -T dashboard test ! -e /run/secrets

# Exercise TCP password authentication, avoiding local socket trust.
docker compose exec -T -u postgres db sh -ec '
    export PGPASSWORD="$(cat /run/secrets/db_app_password)"
    exec psql -X -w -h 127.0.0.1 -U dashboard_app -d sales_dashboard -v ON_ERROR_STOP=1
' <<'SQL'
BEGIN;
DO $$
BEGIN
    IF current_user <> 'dashboard_app' OR current_database() <> 'sales_dashboard'
       OR EXISTS (SELECT FROM pg_roles WHERE rolname = current_user AND
          (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls))
       OR has_schema_privilege('dashboard', 'CREATE')
       OR has_table_privilege('dashboard.dashboard_settings', 'TRUNCATE') THEN
        RAISE EXCEPTION 'Unexpected database role or privileges';
    END IF;
    IF NOT EXISTS (
        SELECT FROM information_schema.columns
        WHERE table_schema = 'dashboard' AND table_name = 'dashboard_settings'
          AND column_name = 'revenue_target' AND data_type = 'numeric'
          AND numeric_precision = 20 AND numeric_scale = 2 AND is_nullable = 'YES'
    ) THEN
        RAISE EXCEPTION 'Unexpected monetary column definition';
    END IF;
    IF EXISTS (SELECT FROM dashboard.dashboard_settings) THEN
        RAISE EXCEPTION 'Expected an empty profile';
    END IF;
    INSERT INTO dashboard.dashboard_settings(company_name, currency)
        VALUES ('Training Shop', 'PKR');
    UPDATE dashboard.dashboard_settings SET revenue_target = 999999999999999999.99;
    IF (SELECT revenue_target FROM dashboard.dashboard_settings)
        IS DISTINCT FROM 999999999999999999.99 THEN
        RAISE EXCEPTION 'Precision lost';
    END IF;
    BEGIN
        INSERT INTO dashboard.dashboard_settings(company_name, currency) VALUES ('Second', 'USD');
        RAISE EXCEPTION 'Second profile allowed';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;
    BEGIN
        UPDATE dashboard.dashboard_settings SET company_name = ' ';
        RAISE EXCEPTION 'Blank company allowed';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        UPDATE dashboard.dashboard_settings SET currency = 'XYZ';
        RAISE EXCEPTION 'Unsupported currency allowed';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        UPDATE dashboard.dashboard_settings SET revenue_target = 0;
        RAISE EXCEPTION 'Zero target allowed';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        DELETE FROM dashboard.dashboard_settings;
        RAISE EXCEPTION 'Delete allowed';
    EXCEPTION WHEN insufficient_privilege THEN NULL;
    END;
    BEGIN
        CREATE TABLE dashboard.forbidden (id int);
        RAISE EXCEPTION 'DDL allowed';
    EXCEPTION WHEN insufficient_privilege THEN NULL;
    END;
END $$;
ROLLBACK;
SQL

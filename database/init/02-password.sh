#!/bin/sh
set -eu
# psql hashes the password client-side. Supply both prompts over stdin.
secret=/run/secrets/db_app_password
test -s "$secret"
cat "$secret" "$secret" | psql -X -v ON_ERROR_STOP=1 \
    -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c '\password dashboard_app'

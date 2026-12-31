#!/usr/bin/env bash
# Run with the project's database online and application writers stopped.
set -euo pipefail
umask 077
mkdir -p backups
directory=$(mktemp -d backups/settings.XXXXXXXX)
archive="$directory/sales_dashboard.dump"
admin() { docker compose exec -T -u postgres db "$@"; }
admin pg_dump --format=custom -U dashboard_admin -d sales_dashboard > "$archive"
admin pg_restore --list < "$archive" > /dev/null
(cd "$directory" && sha256sum sales_dashboard.dump > SHA256SUMS)
echo "Archive and checksum written to $directory. Test restoration before upgrading."

"""Exercise the actual restricted login from the API container."""
from psycopg.errors import ForeignKeyViolation, InsufficientPrivilege
from api.database import connect

with connect() as db:
    for statement in (
        "UPDATE dashboard.dashboard_settings SET id=1",
        "UPDATE dashboard.dashboard_settings SET updated_at=now()",
        "UPDATE dashboard.settings_history SET currency='USD'",
        "DELETE FROM dashboard.settings_history",
        "TRUNCATE dashboard.settings_history",
        "DROP TABLE dashboard.settings_history",
        "ALTER TABLE dashboard.dashboard_settings ADD COLUMN forbidden int",
        "UPDATE dashboard.alembic_version SET version_num='wrong'",
        "SET ROLE dashboard_admin",
        "CREATE TEMP TABLE forbidden(id int)",
        "CREATE SCHEMA forbidden",
    ):
        try:
            with db.transaction(force_rollback=True):
                db.execute(statement)
        except InsufficientPrivilege:
            continue
        raise AssertionError(statement)
    try:
        with db.transaction(force_rollback=True):
            db.execute("""INSERT INTO dashboard.settings_history
                (settings_id,company_name,currency,saved_at) VALUES (2,'Training','USD',now())""")
    except ForeignKeyViolation:
        pass
    else:
        raise AssertionError("Missing foreign key")
print("Restricted application login and foreign key verified")

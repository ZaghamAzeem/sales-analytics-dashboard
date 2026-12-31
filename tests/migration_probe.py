"""Run only in the maintenance image against the probe's temporary cluster."""
from pathlib import Path

from sqlalchemy import URL, create_engine

from database.migrate import migrate
from database.verify import UnsafeSchema

engine = create_engine(URL.create(
    "postgresql+psycopg", username="dashboard_admin", host="db", port=55432,
    database="sales_dashboard", password=Path("/run/secrets/db_admin_password").read_text().strip(),
), hide_parameters=True)


def reject(statement):
    with engine.connect() as db:
        db.exec_driver_sql(statement)
        try:
            migrate(db)
        except UnsafeSchema:
            return
        raise AssertionError("Accepted drift")


with engine.connect() as db:
    migrate(db)
    assert not db.exec_driver_sql("SELECT * FROM dashboard.settings_history").all()
    # Leaving the connection rolls back both the stamp and upgrade.

for drift in (
    "ALTER TABLE dashboard.dashboard_settings DISABLE TRIGGER update_timestamp",
    "ALTER TABLE dashboard.dashboard_settings ALTER revenue_target TYPE numeric(19,2)",
    "ALTER TABLE dashboard.dashboard_settings DROP CONSTRAINT dashboard_settings_currency_check",
    "GRANT DELETE ON dashboard.dashboard_settings TO dashboard_app",
    "CREATE TABLE dashboard.unexpected (id int)",
    "CREATE TABLE public.dashboard_settings (id int)",
    "CREATE POLICY unexpected ON dashboard.dashboard_settings USING (true)",
    "ALTER ROLE dashboard_app CREATEDB",
    "DROP TABLE dashboard.dashboard_settings",
):
    reject(drift)

with engine.begin() as db:
    assert db.exec_driver_sql("SELECT to_regclass('dashboard.alembic_version')").scalar() is None
    db.exec_driver_sql("""INSERT INTO dashboard.dashboard_settings
        (company_name,currency,revenue_target,updated_at)
        VALUES ('Training','USD',999999999999999999.99,'2025-01-01 10:00:00+00')""")
    original = db.exec_driver_sql("SELECT * FROM dashboard.dashboard_settings").one()

for _ in range(2):
    with engine.begin() as db:
        migrate(db)
        assert db.exec_driver_sql("SELECT * FROM dashboard.dashboard_settings").one() == original
        assert db.exec_driver_sql("SELECT * FROM dashboard.settings_history").one()[1:] == original

reject("UPDATE dashboard.alembic_version SET version_num='unknown'")
reject("GRANT UPDATE ON dashboard.settings_history TO dashboard_app")
print("Legacy adoption, drift rejection and repeat migration passed")

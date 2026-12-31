"""Explicit, transactional Alembic entry point. Never imported by FastAPI."""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine
from sqlalchemy.pool import NullPool

from database.verify import FRESH, MIGRATIONS, UnsafeSchema, check_security, require, verify


def migrate(db):
    db.exec_driver_sql("SET LOCAL search_path = pg_catalog")
    db.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
    require(db.exec_driver_sql("SELECT pg_try_advisory_xact_lock(802001)").scalar(),
            "Another migration is running")
    check_security(db)
    marker = db.exec_driver_sql("""
        SELECT obj_description(oid,'pg_namespace') FROM pg_namespace WHERE nspname='dashboard'
    """).scalar()
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    config.attributes["connection"] = db
    if marker == FRESH:
        verify(db, None, False)
        db.exec_driver_sql("COMMENT ON SCHEMA dashboard IS NULL")
    else:
        require(marker is None, "Unexpected bootstrap marker")
        tables = set(db.exec_driver_sql("""
            SELECT relname FROM pg_class WHERE relnamespace='dashboard'::regnamespace
              AND relkind='r'
        """).scalars())
        require("dashboard_settings" in tables, "Missing Lecture 7 table")
        db.exec_driver_sql("LOCK TABLE ONLY dashboard.dashboard_settings IN ACCESS EXCLUSIVE MODE")
        versioned = "alembic_version" in tables
        revision = "history" if "settings_history" in tables else "baseline"
        require(versioned or revision == "baseline", "Unversioned history")
        verify(db, revision, versioned)
        require(db.exec_driver_sql("""
            SELECT count(*) <= 1 AND coalesce(bool_and(id=1 AND btrim(company_name)<>''
                AND currency IN ('PKR','USD','EUR','GBP','AED','INR')
                AND (revenue_target IS NULL OR (revenue_target>0 AND revenue_target<>'NaN'))
                AND isfinite(updated_at)), true)
            FROM dashboard.dashboard_settings
        """).scalar(), "Invalid saved profile")
        if versioned:
            require(db.exec_driver_sql("SELECT version_num FROM dashboard.alembic_version")
                    .scalars().all() == [revision], "Unexpected Alembic revision")
        else:
            command.stamp(config, "baseline")

    command.upgrade(config, "head")
    verify(db, "history", True)
    require(db.exec_driver_sql("SELECT version_num FROM dashboard.alembic_version")
            .scalars().all() == ["history"], "Upgrade did not reach history revision")


def main():
    password = Path("/run/secrets/db_admin_password").read_text().strip()
    url = URL.create("postgresql+psycopg", username="dashboard_admin", password=password,
                     host="db", database="sales_dashboard")
    engine = create_engine(url, poolclass=NullPool, hide_parameters=True,
                           connect_args={"connect_timeout": 5})
    with engine.begin() as db:
        migrate(db)
    print("Verified dashboard schema at history revision")


if __name__ == "__main__":
    try:
        main()
    except UnsafeSchema as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f"Maintenance failed ({type(error).__name__}). Check database and credentials.") from None

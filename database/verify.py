"""Compare live catalog metadata to reviewed DDL on the same PostgreSQL server."""
from pathlib import Path

from sqlalchemy import text

MIGRATIONS = Path(__file__).parent / "migrations"
FRESH = "Awaiting initial Alembic migration"


class UnsafeSchema(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise UnsafeSchema(reason)


def check_security(db):
    require(db.exec_driver_sql("""
        SELECT current_user='dashboard_admin' AND current_database()='sales_dashboard'
          AND datdba=current_user::regrole AND nspowner=current_user::regrole
          AND rolcanlogin AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolinherit
                                   OR rolreplication OR rolbypassrls)
          AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member=r.oid)
          AND has_database_privilege(r.oid,d.oid,'CONNECT')
          AND NOT has_database_privilege(r.oid,d.oid,'CREATE,TEMP')
          AND has_schema_privilege(r.oid,n.oid,'USAGE')
          AND NOT has_schema_privilege(r.oid,n.oid,'CREATE')
          AND NOT has_schema_privilege(r.oid,'public','CREATE,USAGE')
          AND NOT EXISTS (SELECT FROM aclexplode(nspacl) WHERE grantee=0 OR is_grantable)
          AND NOT EXISTS (SELECT FROM aclexplode(datacl) WHERE grantee=0 OR is_grantable)
          AND NOT EXISTS (SELECT FROM pg_class WHERE relnamespace='public'::regnamespace)
          AND NOT EXISTS (SELECT FROM pg_default_acl WHERE defaclrole=current_user::regrole)
        FROM pg_roles r, pg_database d, pg_namespace n
        WHERE rolname='dashboard_app' AND datname=current_database() AND nspname='dashboard'
    """).scalar(), "Unexpected database, owner, bootstrap privileges or runtime role")


# Include grants at both table and column level. Deparse using pg_catalog only so
# trigger, index and FK names are consistently schema-qualified.
CHECKS = {
    "relations and grants": """
        SELECT relname,relkind,relowner,relpersistence,relrowsecurity,relforcerowsecurity,
               relhasrules,relispartition,relhassubclass,
               ARRAY(SELECT unnest(relacl)::text ORDER BY 1)
        FROM pg_class WHERE relnamespace=:ns""",
    "columns, defaults and grants": """
        SELECT relname,attnum,attname,atttypid,atttypmod,attnotnull,attidentity,
               attgenerated,attcollation,pg_get_expr(adbin,adrelid),
               ARRAY(SELECT unnest(attacl)::text ORDER BY 1)
        FROM pg_class c JOIN pg_attribute ON c.oid=attrelid
        LEFT JOIN pg_attrdef ON adrelid=c.oid AND adnum=attnum
        WHERE relnamespace=:ns AND attnum>0 AND relkind='r'""",
    "constraints": """
        SELECT conname,convalidated,pg_get_constraintdef(oid)
        FROM pg_constraint WHERE connamespace=:ns""",
    "indexes": """
        SELECT indisvalid,indisready,pg_get_indexdef(indexrelid)
        FROM pg_index JOIN pg_class ON oid=indexrelid WHERE relnamespace=:ns""",
    "triggers": """
        SELECT tgenabled,tgisinternal,CASE WHEN NOT tgisinternal THEN pg_get_triggerdef(t.oid) END
        FROM pg_trigger t JOIN pg_class c ON c.oid=tgrelid WHERE relnamespace=:ns""",
    "functions": """
        SELECT proname,proowner,proacl::text,pg_get_functiondef(oid)
        FROM pg_proc WHERE pronamespace=:ns""",
    "identity": """
        SELECT seqtypid,seqstart,seqincrement,seqmax,seqmin,seqcache,seqcycle
        FROM pg_sequence JOIN pg_class ON oid=seqrelid WHERE relnamespace=:ns""",
    "policies": """
        SELECT polname FROM pg_policy JOIN pg_class ON pg_class.oid=polrelid
        WHERE relnamespace=:ns""",
    "types": "SELECT typname,typtype FROM pg_type WHERE typnamespace=:ns",
}


def signature(db, schema):
    ns = db.scalar(text("SELECT oid FROM pg_namespace WHERE nspname=:name"), {"name": schema})
    return {key: sorted(map(str, db.execute(text(sql), {"ns": ns})))
            for key, sql in CHECKS.items()}


def verify(db, revision, versioned):
    actual = signature(db, "dashboard")
    # A savepoint lets us discard the reference objects without touching live data.
    scratch = db.begin_nested()
    try:
        db.exec_driver_sql("CREATE SCHEMA lecture8_reference")
        if revision:
            for name in ("baseline", "history"):
                ddl = (MIGRATIONS / f"{name}.sql").read_text()
                db.exec_driver_sql(ddl.replace("dashboard.", "lecture8_reference."))
                if name == revision:
                    break
        if versioned:
            db.exec_driver_sql("""CREATE TABLE lecture8_reference.alembic_version (
                version_num varchar(32) NOT NULL CONSTRAINT alembic_version_pkc PRIMARY KEY)""")
        expected = signature(db, "lecture8_reference")
    finally:
        scratch.rollback()
    for key, rows in expected.items():
        require(actual[key] == sorted(row.replace("lecture8_reference.", "dashboard.") for row in rows),
                f"Unexpected {key} for {revision or 'fresh bootstrap'}")

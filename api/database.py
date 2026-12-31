"""One lazy pool per process. Only the restricted application login is accepted."""
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


def connect():
    password = Path(os.environ["DB_PASSWORD_FILE"]).read_text(encoding="ascii").strip()
    if not password or "\x00" in password:
        raise OSError("Invalid secret")
    return psycopg.connect(
        host="db", port=5432, dbname="sales_dashboard", user="dashboard_app",
        password=password, connect_timeout=3,
        options="-c statement_timeout=3000 -c lock_timeout=2000",
    )


engine = create_engine(
    "postgresql+psycopg://", creator=connect, hide_parameters=True,
    pool_size=3, max_overflow=2, pool_timeout=2, pool_recycle=1800, pool_pre_ping=True,
)


@contextmanager
def transaction():
    try:
        with Session(engine) as session, session.begin():
            yield session
    except (OSError, KeyError, UnicodeError, psycopg.Error, SQLAlchemyError):
        raise HTTPException(503, "Settings database unavailable") from None

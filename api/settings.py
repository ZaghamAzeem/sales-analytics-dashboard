"""Single-profile persistence for the internal settings API."""

import os
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal

import psycopg
from fastapi import HTTPException
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field, field_validator


class SettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_name: str = Field(min_length=1, max_length=60)
    currency: Literal["PKR", "USD", "EUR", "GBP", "AED", "INR"]
    revenue_target: str | None = Field(default=None, pattern=r"^[0-9]{1,18}(?:\.[0-9]{1,2})?$")

    @field_validator("company_name")
    @classmethod
    def validate_name(cls, value):
        if not value.strip() or not value.isprintable():
            raise ValueError("Invalid company name")
        return value.strip()

    @field_validator("revenue_target")
    @classmethod
    def positive_target(cls, value):
        if value is not None and Decimal(value) <= 0:
            raise ValueError("Target must be positive")
        return value


class SavedSettings(BaseModel):
    company_name: str
    currency: str
    revenue_target: Decimal | None
    updated_at: datetime


@contextmanager
def database():
    try:
        password = Path(os.environ["DB_PASSWORD_FILE"]).read_text(encoding="ascii").strip()
        if not password or "\x00" in password:
            raise OSError("Invalid secret")
        with psycopg.connect(
            host="db", port=5432, dbname="sales_dashboard", user="dashboard_app",
            password=password, row_factory=dict_row, connect_timeout=3,
            options="-c statement_timeout=3000 -c lock_timeout=2000",
        ) as connection:
            yield connection
    except (OSError, KeyError, UnicodeError, psycopg.Error):
        raise HTTPException(503, "Settings database unavailable") from None


def load_settings():
    with database() as connection:
        return connection.execute("""
            SELECT company_name, currency, revenue_target, updated_at
            FROM dashboard.dashboard_settings WHERE id = 1
        """).fetchone()


def save_settings(profile: SettingsInput, *, create_only: bool = False):
    target = Decimal(profile.revenue_target) if profile.revenue_target is not None else None
    insert = """
        INSERT INTO dashboard.dashboard_settings (company_name, currency, revenue_target)
        VALUES (%s, %s, %s) ON CONFLICT (id)
    """
    conflict = "DO NOTHING" if create_only else """
        DO UPDATE SET company_name = EXCLUDED.company_name,
                      currency = EXCLUDED.currency,
                      revenue_target = EXCLUDED.revenue_target
    """
    returning = " RETURNING company_name, currency, revenue_target, updated_at"
    with database() as connection:
        return connection.execute(insert + conflict + returning,
                                  (profile.company_name, profile.currency, target)).fetchone()

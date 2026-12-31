"""Single-profile persistence for the internal settings API."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from api.database import transaction
from api.models import History, Settings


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


class Snapshot(BaseModel):
    history_id: int
    company_name: str
    currency: str
    revenue_target: Decimal | None
    saved_at: datetime


def load_settings():
    with transaction() as session:
        row = session.get(Settings, 1)
        return SavedSettings.model_validate(row, from_attributes=True) if row else None


def recent_history(limit: int):
    query = select(History).where(History.settings_id == 1).order_by(History.history_id.desc())
    with transaction() as session:
        return [Snapshot.model_validate(row, from_attributes=True)
                for row in session.scalars(query.limit(limit))]


def save_settings(profile: SettingsInput, *, create_only: bool = False):
    fields = profile.model_dump()
    if profile.revenue_target is not None:
        fields["revenue_target"] = Decimal(profile.revenue_target)
    statement = insert(Settings).values(**fields)
    if create_only:
        statement = statement.on_conflict_do_nothing(index_elements=[Settings.id])
    else:
        statement = statement.on_conflict_do_update(
            index_elements=[Settings.id],
            set_={key: statement.excluded[key] for key in fields},
        )
    with transaction() as session:
        row = session.scalar(statement.returning(Settings))
        if row is None:
            return None
        saved = SavedSettings.model_validate(row, from_attributes=True)
        session.add(History(settings_id=row.id, saved_at=row.updated_at,
                            **saved.model_dump(exclude={"updated_at"})))
        return saved

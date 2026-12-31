"""Mappings only. Alembic owns all schema changes."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (BigInteger, CheckConstraint, DateTime, ForeignKey, Identity,
                        Index, MetaData, Numeric, SmallInteger, String, text)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(schema="dashboard")


class ProfileFields:
    company_name: Mapped[str] = mapped_column(String(60))
    currency: Mapped[str] = mapped_column(String(3))
    revenue_target: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))


def checks():
    return (
        CheckConstraint("company_name ~ '[^[:space:]]'"),
        CheckConstraint("currency IN ('PKR','USD','EUR','GBP','AED','INR')"),
        CheckConstraint("revenue_target > 0 AND revenue_target <> 'NaN'"),
    )


class Settings(ProfileFields, Base):
    __tablename__ = "dashboard_settings"
    __table_args__ = (*checks(), CheckConstraint("id = 1"))

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, server_default=text("1"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"),
        server_onupdate=text("statement_timestamp()"))


class History(ProfileFields, Base):
    __tablename__ = "settings_history"
    __table_args__ = (*checks(), Index("recent_history", "settings_id", "history_id"))

    history_id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    settings_id: Mapped[int] = mapped_column(
        ForeignKey("dashboard.dashboard_settings.id", ondelete="RESTRICT"))
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

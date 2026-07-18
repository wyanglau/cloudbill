"""SQLAlchemy models: daily cost records and detected anomalies."""

from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, Numeric, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Exact decimal storage in Postgres; asdecimal=False yields plain floats in Python
# so service-layer math stays simple. Display values are rounded at the API boundary.
MONEY = Numeric(14, 6, asdecimal=False)


class Base(DeclarativeBase):
    pass


class CostRecord(Base):
    """One provider/service/day spend amount."""

    __tablename__ = "cost_records"
    __table_args__ = (
        UniqueConstraint("provider", "service", "usage_date", name="uq_cost_provider_service_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(32), index=True)
    service: Mapped[str] = mapped_column(String(255), index=True)
    usage_date: Mapped[date] = mapped_column(Date, index=True)
    amount: Mapped[float] = mapped_column(MONEY)
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AnomalyRecord(Base):
    """A flagged day-over-day spend spike for one provider/service/day."""

    __tablename__ = "anomalies"
    __table_args__ = (
        UniqueConstraint("provider", "service", "usage_date", name="uq_anomaly_provider_service_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(32), index=True)
    service: Mapped[str] = mapped_column(String(255))
    usage_date: Mapped[date] = mapped_column(Date, index=True)
    previous_amount: Mapped[float] = mapped_column(MONEY)
    current_amount: Mapped[float] = mapped_column(MONEY)
    pct_change: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

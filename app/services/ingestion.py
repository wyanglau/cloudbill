"""Ingestion pipeline: fetch provider costs -> upsert -> scan for anomalies."""

import logging
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import AnomalyRecord, CostRecord
from app.providers.base import CostProvider, DailyServiceCost
from app.services.anomaly import detect_anomalies

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class IngestResult:
    provider: str
    start: date
    end: date
    records_upserted: int
    anomalies_detected: int


def ingest_costs(db: Session, provider: CostProvider, start: date, end: date) -> IngestResult:
    """Fetch [start, end] costs from the provider, upsert them, and record any new
    anomalies (using the day before `start` as extra baseline). Commits on success."""
    costs = provider.fetch_daily_costs(start, end)
    upserted = _upsert_costs(db, costs)
    new_anomalies = scan_and_record_anomalies(
        db, provider.name, start - timedelta(days=1), end
    )
    db.commit()
    logger.info(
        "Ingested %s: %d records upserted, %d new anomalies (%s..%s)",
        provider.name, upserted, new_anomalies, start, end,
    )
    return IngestResult(
        provider=provider.name,
        start=start,
        end=end,
        records_upserted=upserted,
        anomalies_detected=new_anomalies,
    )


def _upsert_costs(db: Session, costs: tuple[DailyServiceCost, ...]) -> int:
    """Insert new rows / update changed amounts. Returns rows written (unchanged skipped)."""
    written = 0
    for cost in costs:
        existing = db.execute(
            select(CostRecord).where(
                CostRecord.provider == cost.provider,
                CostRecord.service == cost.service,
                CostRecord.usage_date == cost.usage_date,
            )
        ).scalar_one_or_none()
        if existing is None:
            db.add(
                CostRecord(
                    provider=cost.provider,
                    service=cost.service,
                    usage_date=cost.usage_date,
                    amount=cost.amount,
                    currency=cost.currency,
                )
            )
            written += 1
        elif existing.amount != cost.amount or existing.currency != cost.currency:
            existing.amount = cost.amount
            existing.currency = cost.currency
            written += 1
    db.flush()
    return written


def scan_and_record_anomalies(
    db: Session, provider_name: str, start: date, end: date
) -> int:
    """Run detection over stored records in [start, end]; persist anomalies not yet
    recorded. Returns the number of newly recorded anomalies. Does not commit."""
    settings = get_settings()
    rows = db.execute(
        select(CostRecord).where(
            CostRecord.provider == provider_name,
            CostRecord.usage_date >= start,
            CostRecord.usage_date <= end,
        )
    ).scalars().all()

    anomalies = detect_anomalies(
        rows,
        threshold_pct=settings.anomaly_threshold_pct,
        min_prev_spend=settings.anomaly_min_spend_usd,
    )

    recorded = 0
    for anomaly in anomalies:
        already = db.execute(
            select(AnomalyRecord.id).where(
                AnomalyRecord.provider == anomaly.provider,
                AnomalyRecord.service == anomaly.service,
                AnomalyRecord.usage_date == anomaly.usage_date,
            )
        ).scalar_one_or_none()
        if already is None:
            db.add(
                AnomalyRecord(
                    provider=anomaly.provider,
                    service=anomaly.service,
                    usage_date=anomaly.usage_date,
                    previous_amount=anomaly.previous_amount,
                    current_amount=anomaly.current_amount,
                    pct_change=anomaly.pct_change,
                )
            )
            recorded += 1
    db.flush()
    return recorded

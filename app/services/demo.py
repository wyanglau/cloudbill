"""Demo-mode data lifecycle: seed on startup, reset on demand."""

import logging
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import AnomalyRecord, CostRecord
from app.providers.demo import CATALOGS, DemoCostProvider
from app.services.ingestion import ingest_costs

logger = logging.getLogger(__name__)

DEMO_DAYS = 30


class DemoModeDisabledError(Exception):
    """A demo-only operation was requested while DEMO_MODE is off."""


@dataclass(frozen=True)
class DemoSeedResult:
    providers: tuple[str, ...]
    records_upserted: int
    anomalies_detected: int


def seed_demo_data(db: Session, days: int = DEMO_DAYS) -> DemoSeedResult:
    """Ingest synthetic data for every demo provider. Idempotent (upserts)."""
    end = date.today()
    start = end - timedelta(days=days)
    records = 0
    anomalies = 0
    for provider_name in sorted(CATALOGS):
        result = ingest_costs(db, DemoCostProvider(provider_name), start, end)
        records += result.records_upserted
        anomalies += result.anomalies_detected
    logger.info("Demo seed: %d records, %d anomalies", records, anomalies)
    return DemoSeedResult(
        providers=tuple(sorted(CATALOGS)),
        records_upserted=records,
        anomalies_detected=anomalies,
    )


def reset_demo_data(db: Session) -> DemoSeedResult:
    """Wipe all cost/anomaly rows and re-seed. Only allowed in demo mode."""
    if not get_settings().demo_mode:
        raise DemoModeDisabledError(
            "Demo reset is only available when DEMO_MODE=true."
        )
    db.execute(delete(AnomalyRecord))
    db.execute(delete(CostRecord))
    db.commit()
    return seed_demo_data(db)

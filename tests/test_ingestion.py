from datetime import date

from sqlalchemy import select

from app.db.models import AnomalyRecord, CostRecord
from app.providers.base import CostProvider, DailyServiceCost
from app.services.ingestion import ingest_costs


class FakeProvider(CostProvider):
    name = "aws"

    def __init__(self, costs):
        self._costs = tuple(costs)

    def fetch_daily_costs(self, start, end):
        return self._costs


def daily(day: int, amount: float, service: str = "EC2") -> DailyServiceCost:
    return DailyServiceCost(
        provider="aws", service=service, usage_date=date(2026, 7, day), amount=amount
    )


def test_ingest_inserts_records_and_detects_spike(db):
    provider = FakeProvider([daily(1, 10.0), daily(2, 25.0)])

    result = ingest_costs(db, provider, date(2026, 7, 1), date(2026, 7, 2))

    assert result.records_upserted == 2
    assert result.anomalies_detected == 1
    anomaly = db.execute(select(AnomalyRecord)).scalar_one()
    assert anomaly.service == "EC2"
    assert anomaly.usage_date == date(2026, 7, 2)
    assert float(anomaly.pct_change) == 150.0


def test_ingest_is_idempotent(db):
    provider = FakeProvider([daily(1, 10.0), daily(2, 25.0)])
    ingest_costs(db, provider, date(2026, 7, 1), date(2026, 7, 2))

    result = ingest_costs(db, provider, date(2026, 7, 1), date(2026, 7, 2))

    assert result.records_upserted == 0  # nothing changed
    assert result.anomalies_detected == 0  # anomaly already recorded
    assert len(db.execute(select(CostRecord)).scalars().all()) == 2
    assert len(db.execute(select(AnomalyRecord)).scalars().all()) == 1


def test_ingest_updates_changed_amounts(db):
    ingest_costs(db, FakeProvider([daily(1, 10.0)]), date(2026, 7, 1), date(2026, 7, 1))

    result = ingest_costs(db, FakeProvider([daily(1, 12.0)]), date(2026, 7, 1), date(2026, 7, 1))

    assert result.records_upserted == 1
    record = db.execute(select(CostRecord)).scalar_one()
    assert float(record.amount) == 12.0


def test_anomaly_uses_day_before_window_as_baseline(db):
    # Baseline day ingested earlier; new ingest covers only the spike day.
    ingest_costs(db, FakeProvider([daily(1, 10.0)]), date(2026, 7, 1), date(2026, 7, 1))

    result = ingest_costs(db, FakeProvider([daily(2, 30.0)]), date(2026, 7, 2), date(2026, 7, 2))

    assert result.anomalies_detected == 1

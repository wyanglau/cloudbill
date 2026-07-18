"""Seed ~30 days of synthetic AWS cost data (with an EC2 spike) for local demos.

Idempotent: existing provider/service/day rows are left untouched.
Run: python -m scripts.seed_demo
"""

import random
from datetime import date, timedelta

from sqlalchemy import select

from app.db.models import CostRecord
from app.db.session import get_session_factory, init_db
from app.services.ingestion import scan_and_record_anomalies

DAYS = 30
SPIKE_DAYS_AGO = 2
SPIKE_FACTOR = 2.4

# service -> typical daily spend (USD)
BASELINES = {
    "Amazon Elastic Compute Cloud - Compute": 42.0,
    "Amazon Relational Database Service": 18.0,
    "Amazon Simple Storage Service": 6.5,
    "AWS Lambda": 3.2,
    "AmazonCloudWatch": 1.8,
}
SPIKE_SERVICE = "Amazon Elastic Compute Cloud - Compute"


def main() -> None:
    init_db()
    rng = random.Random(42)
    session = get_session_factory()()
    today = date.today()
    inserted = 0
    try:
        for offset in range(DAYS, 0, -1):
            day = today - timedelta(days=offset)
            for service, baseline in BASELINES.items():
                amount = round(baseline * rng.uniform(0.9, 1.1), 4)
                if service == SPIKE_SERVICE and offset == SPIKE_DAYS_AGO:
                    amount = round(baseline * SPIKE_FACTOR, 4)
                exists = session.execute(
                    select(CostRecord.id).where(
                        CostRecord.provider == "aws",
                        CostRecord.service == service,
                        CostRecord.usage_date == day,
                    )
                ).scalar_one_or_none()
                if exists is None:
                    session.add(
                        CostRecord(
                            provider="aws", service=service, usage_date=day, amount=amount
                        )
                    )
                    inserted += 1
        session.flush()
        new_anomalies = scan_and_record_anomalies(
            session, "aws", today - timedelta(days=DAYS + 1), today
        )
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

    print(f"Seeded {inserted} cost records over the last {DAYS} days.")
    print(f"Recorded {new_anomalies} new anomalies (expected: EC2 spike "
          f"{SPIKE_DAYS_AGO} days ago at ~{(SPIKE_FACTOR - 1) * 100:.0f}% over baseline).")
    print("Open http://localhost:8000 to see the dashboard.")


if __name__ == "__main__":
    main()

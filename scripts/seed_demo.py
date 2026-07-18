"""Seed 30 days of synthetic multi-cloud demo data (aws + gcp + azure).

Uses the same deterministic demo providers as DEMO_MODE, so output is stable
and idempotent across runs. Works regardless of the DEMO_MODE env var.

Run: python -m scripts.seed_demo
"""

from app.db.session import get_session_factory, init_db
from app.services.demo import DEMO_DAYS, seed_demo_data


def main() -> None:
    init_db()
    session = get_session_factory()()
    try:
        result = seed_demo_data(session)
    finally:
        session.close()

    print(
        f"Seeded {result.records_upserted} cost records over the last {DEMO_DAYS} days "
        f"for: {', '.join(result.providers)}."
    )
    print(f"Recorded {result.anomalies_detected} new anomalies (each provider has a scripted spike).")
    print("Open http://localhost:8000 to browse the webapp.")


if __name__ == "__main__":
    main()

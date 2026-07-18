from datetime import date, timedelta

from app.services.digest import compute_weekly_digest, generate_weekly_digest
from tests.conftest import add_cost

TODAY = date(2026, 7, 17)  # digest period: 7/10-7/16; previous: 7/3-7/9


def seed_two_weeks(db):
    for offset in range(1, 8):  # current week: $10/day EC2, $2/day S3
        day = TODAY - timedelta(days=offset)
        add_cost(db, "EC2", day, 10.0)
        add_cost(db, "S3", day, 2.0)
    for offset in range(8, 15):  # previous week: $5/day EC2, $2/day S3
        day = TODAY - timedelta(days=offset)
        add_cost(db, "EC2", day, 5.0)
        add_cost(db, "S3", day, 2.0)
    db.commit()


def test_week_over_week_math(db):
    seed_two_weeks(db)

    digest = compute_weekly_digest(db, today=TODAY)

    assert digest.period_start == date(2026, 7, 10)
    assert digest.period_end == date(2026, 7, 16)
    assert digest.total_current == 84.0  # 7 * (10 + 2)
    assert digest.total_previous == 49.0  # 7 * (5 + 2)
    assert digest.pct_change == 71.43
    assert digest.top_drivers[0].service == "EC2"
    assert digest.top_drivers[0].amount == 70.0
    biggest = digest.biggest_changes[0]
    assert (biggest.service, biggest.delta, biggest.pct_change) == ("EC2", 35.0, 100.0)


def test_empty_database(db):
    digest = compute_weekly_digest(db, today=TODAY)
    assert digest.total_current == 0
    assert digest.pct_change is None
    assert digest.top_drivers == ()


def test_fallback_narrative_without_ai(db):
    seed_two_weeks(db)

    digest = generate_weekly_digest(db, ai=None, today=TODAY)

    assert "$84.00" in digest.narrative
    assert "EC2" in digest.narrative
    assert "Recommendations" in digest.narrative


def test_ai_narrative_used_when_client_present(db):
    seed_two_weeks(db)

    class FakeAI:
        model = "fake-model"

        def complete(self, system, user):
            assert "84.0" in user  # digest data passed to the model
            return "AI digest narrative"

    digest = generate_weekly_digest(db, ai=FakeAI(), today=TODAY)

    assert digest.narrative == "AI digest narrative"


def test_to_dict_serializes_dates(db):
    seed_two_weeks(db)
    payload = compute_weekly_digest(db, today=TODAY).to_dict()
    assert payload["period_start"] == "2026-07-10"
    assert isinstance(payload["top_drivers"], list)

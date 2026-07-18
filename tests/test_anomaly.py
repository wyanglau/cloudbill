from dataclasses import dataclass
from datetime import date

from app.services.anomaly import detect_anomalies


@dataclass(frozen=True)
class Cost:
    provider: str
    service: str
    usage_date: date
    amount: float


def cost(day: int, amount: float, service: str = "EC2", provider: str = "aws") -> Cost:
    return Cost(provider=provider, service=service, usage_date=date(2026, 7, day), amount=amount)


def test_flags_spike_above_threshold():
    anomalies = detect_anomalies([cost(1, 10.0), cost(2, 13.0)])
    assert len(anomalies) == 1
    a = anomalies[0]
    assert (a.provider, a.service, a.usage_date) == ("aws", "EC2", date(2026, 7, 2))
    assert a.previous_amount == 10.0
    assert a.current_amount == 13.0
    assert a.pct_change == 30.0


def test_exactly_threshold_is_not_flagged():
    assert detect_anomalies([cost(1, 10.0), cost(2, 12.0)]) == ()


def test_drop_is_not_flagged():
    assert detect_anomalies([cost(1, 10.0), cost(2, 5.0)]) == ()


def test_previous_day_below_min_spend_is_ignored():
    assert detect_anomalies([cost(1, 0.5), cost(2, 5.0)], min_prev_spend=1.0) == ()


def test_gap_in_data_is_not_compared():
    # July 1 -> July 3 is not consecutive; no baseline for July 3
    assert detect_anomalies([cost(1, 10.0), cost(3, 50.0)]) == ()


def test_services_are_independent():
    records = [
        cost(1, 10.0, service="EC2"),
        cost(2, 30.0, service="EC2"),
        cost(1, 10.0, service="S3"),
        cost(2, 10.5, service="S3"),
    ]
    anomalies = detect_anomalies(records)
    assert [a.service for a in anomalies] == ["EC2"]


def test_custom_threshold():
    records = [cost(1, 10.0), cost(2, 11.5)]
    assert detect_anomalies(records, threshold_pct=20.0) == ()
    assert len(detect_anomalies(records, threshold_pct=10.0)) == 1


def test_duplicate_rows_for_same_day_are_summed():
    records = [cost(1, 10.0), cost(2, 8.0), cost(2, 5.0)]
    anomalies = detect_anomalies(records)
    assert len(anomalies) == 1
    assert anomalies[0].current_amount == 13.0


def test_results_sorted_by_date():
    records = [cost(1, 10.0), cost(2, 20.0), cost(3, 40.0)]
    anomalies = detect_anomalies(records)
    assert [a.usage_date.day for a in anomalies] == [2, 3]

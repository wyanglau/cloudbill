"""Anomaly detection: pure day-over-day spike analysis, no DB access."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol


class CostLike(Protocol):
    """Anything with per-day cost attributes (DailyServiceCost, CostRecord, ...)."""

    provider: str
    service: str
    usage_date: date
    amount: float


@dataclass(frozen=True)
class Anomaly:
    provider: str
    service: str
    usage_date: date
    previous_amount: float
    current_amount: float
    pct_change: float


def detect_anomalies(
    records: Iterable[CostLike],
    *,
    threshold_pct: float = 20.0,
    min_prev_spend: float = 1.0,
) -> tuple[Anomaly, ...]:
    """Flag days where a service's spend rose strictly more than threshold_pct vs the
    previous calendar day.

    Days whose previous-day spend is below min_prev_spend are skipped (penny noise),
    as are days with no previous-day data (gaps).
    TODO: also flag brand-new services appearing with significant spend.
    """
    daily: dict[tuple[str, str], dict[date, float]] = defaultdict(dict)
    for record in records:
        key = (record.provider, record.service)
        daily[key][record.usage_date] = daily[key].get(record.usage_date, 0.0) + record.amount

    found: list[Anomaly] = []
    for (provider, service), by_day in daily.items():
        for day, amount in by_day.items():
            previous = by_day.get(day - timedelta(days=1))
            if previous is None or previous < min_prev_spend:
                continue
            pct = (amount - previous) / previous * 100.0
            if pct > threshold_pct:
                found.append(
                    Anomaly(
                        provider=provider,
                        service=service,
                        usage_date=day,
                        previous_amount=round(previous, 6),
                        current_amount=round(amount, 6),
                        pct_change=round(pct, 2),
                    )
                )
    return tuple(sorted(found, key=lambda a: (a.usage_date, a.provider, a.service)))

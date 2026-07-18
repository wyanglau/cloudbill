"""Demo provider: deterministic synthetic daily costs for any supported provider.

Used when DEMO_MODE=true so the whole product (multi-cloud chart, anomalies,
chat, digest) can be presented without cloud credentials. Amounts are seeded by
(provider, service, date), so repeated fetches and restarts produce identical
data. Each provider catalog includes one scripted spike so anomaly detection
always has something to show.
"""

import random
from dataclasses import dataclass
from datetime import date, timedelta

from app.providers.base import CostProvider, DailyServiceCost


@dataclass(frozen=True)
class SpikeSpec:
    service: str
    days_ago: int  # relative to today, so a fresh demo always has a recent spike
    factor: float


# provider -> {service: typical daily USD}
CATALOGS: dict[str, dict[str, float]] = {
    "aws": {
        "Amazon Elastic Compute Cloud - Compute": 42.0,
        "Amazon Relational Database Service": 18.0,
        "Amazon Simple Storage Service": 6.5,
        "AWS Lambda": 3.2,
        "AmazonCloudWatch": 1.8,
    },
    "gcp": {
        "Compute Engine": 28.0,
        "BigQuery": 12.0,
        "Cloud Storage": 4.2,
        "Cloud Run": 2.5,
    },
    "azure": {
        "Virtual Machines": 22.0,
        "Azure SQL Database": 9.0,
        "Blob Storage": 3.1,
        "Azure Functions": 1.2,
    },
}

SPIKES: dict[str, SpikeSpec] = {
    "aws": SpikeSpec(service="Amazon Elastic Compute Cloud - Compute", days_ago=2, factor=2.4),
    "gcp": SpikeSpec(service="BigQuery", days_ago=5, factor=1.9),
    "azure": SpikeSpec(service="Virtual Machines", days_ago=9, factor=1.6),
}

_NOISE_RANGE = (0.88, 1.12)


class DemoCostProvider(CostProvider):
    """Synthetic, deterministic cost source shaped like a real provider."""

    def __init__(self, provider_name: str) -> None:
        if provider_name not in CATALOGS:
            raise ValueError(f"No demo catalog for provider '{provider_name}'")
        self.name = provider_name

    def fetch_daily_costs(self, start: date, end: date) -> tuple[DailyServiceCost, ...]:
        if start > end:
            raise ValueError(f"start ({start}) must be on or before end ({end})")
        spike = SPIKES.get(self.name)
        spike_day = date.today() - timedelta(days=spike.days_ago) if spike else None

        costs: list[DailyServiceCost] = []
        day = start
        while day <= end:
            for service, baseline in CATALOGS[self.name].items():
                amount = baseline * _noise(self.name, service, day)
                if spike and service == spike.service and day == spike_day:
                    amount = baseline * spike.factor
                costs.append(
                    DailyServiceCost(
                        provider=self.name,
                        service=service,
                        usage_date=day,
                        amount=round(amount, 4),
                    )
                )
            day += timedelta(days=1)
        return tuple(costs)


def _noise(provider: str, service: str, day: date) -> float:
    rng = random.Random(f"{provider}:{service}:{day.isoformat()}")
    return rng.uniform(*_NOISE_RANGE)

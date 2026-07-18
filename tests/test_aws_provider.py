from datetime import date

import pytest

from app.providers.aws import AwsCostProvider
from app.providers.base import CostProviderError


class FakeCEClient:
    def __init__(self, pages):
        self._pages = list(pages)
        self.requests = []

    def get_cost_and_usage(self, **kwargs):
        self.requests.append(kwargs)
        return self._pages[len(self.requests) - 1]


class ExplodingClient:
    def get_cost_and_usage(self, **kwargs):
        raise RuntimeError("throttled")


def page(results, next_token=None):
    body = {"ResultsByTime": results}
    if next_token:
        body["NextPageToken"] = next_token
    return body


def bucket(day, groups):
    return {
        "TimePeriod": {"Start": day, "End": day},
        "Groups": [
            {"Keys": [service], "Metrics": {"UnblendedCost": {"Amount": str(amount), "Unit": "USD"}}}
            for service, amount in groups
        ],
    }


def test_parses_daily_costs_and_requests_exclusive_end():
    fake = FakeCEClient([page([bucket("2026-07-01", [("EC2", 12.5), ("S3", 3.25)])])])
    provider = AwsCostProvider(client=fake)

    costs = provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 3))

    assert [(c.service, c.amount, c.usage_date) for c in costs] == [
        ("EC2", 12.5, date(2026, 7, 1)),
        ("S3", 3.25, date(2026, 7, 1)),
    ]
    assert all(c.provider == "aws" and c.currency == "USD" for c in costs)
    request = fake.requests[0]
    assert request["TimePeriod"] == {"Start": "2026-07-01", "End": "2026-07-04"}
    assert request["Granularity"] == "DAILY"
    assert request["GroupBy"] == [{"Type": "DIMENSION", "Key": "SERVICE"}]


def test_follows_pagination():
    fake = FakeCEClient([
        page([bucket("2026-07-01", [("EC2", 1.0)])], next_token="t1"),
        page([bucket("2026-07-02", [("EC2", 2.0)])]),
    ])
    provider = AwsCostProvider(client=fake)

    costs = provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 2))

    assert len(costs) == 2
    assert "NextPageToken" not in fake.requests[0]
    assert fake.requests[1]["NextPageToken"] == "t1"


def test_skips_zero_amounts_and_malformed_groups():
    malformed = {"Keys": [], "Metrics": {}}
    body = page([
        {
            "TimePeriod": {"Start": "2026-07-01", "End": "2026-07-02"},
            "Groups": [
                {"Keys": ["EC2"], "Metrics": {"UnblendedCost": {"Amount": "0", "Unit": "USD"}}},
                malformed,
                {"Keys": ["S3"], "Metrics": {"UnblendedCost": {"Amount": "1.5", "Unit": "USD"}}},
            ],
        },
        {"TimePeriod": {"Start": "not-a-date"}, "Groups": []},
    ])
    provider = AwsCostProvider(client=FakeCEClient([body]))

    costs = provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 1))

    assert [(c.service, c.amount) for c in costs] == [("S3", 1.5)]


def test_api_errors_wrapped_as_provider_error():
    provider = AwsCostProvider(client=ExplodingClient())
    with pytest.raises(CostProviderError, match="throttled"):
        provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 2))


def test_rejects_inverted_range():
    provider = AwsCostProvider(client=FakeCEClient([]))
    with pytest.raises(ValueError):
        provider.fetch_daily_costs(date(2026, 7, 2), date(2026, 7, 1))

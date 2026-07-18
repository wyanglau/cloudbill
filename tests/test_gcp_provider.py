from datetime import date
from types import SimpleNamespace

import pytest

from app.providers.base import CostProviderError, ProviderNotConfiguredError
from app.providers.gcp import GcpCostProvider

TABLE = "my-project.billing.gcp_billing_export_v1_ABC123"


class FakeJob:
    def __init__(self, rows):
        self._rows = rows

    def result(self):
        return iter(self._rows)


class FakeBQClient:
    def __init__(self, rows):
        self._rows = rows
        self.queries = []

    def query(self, sql):
        self.queries.append(sql)
        return FakeJob(self._rows)


class ExplodingBQClient:
    def query(self, sql):
        raise RuntimeError("permission denied on table")


def bq_row(day, service, amount, currency="USD"):
    return SimpleNamespace(usage_date=day, service=service, amount=amount, currency=currency)


def test_parses_export_rows_and_builds_query():
    fake = FakeBQClient([
        bq_row(date(2026, 7, 1), "Compute Engine", 28.5),
        bq_row(date(2026, 7, 1), "BigQuery", 12.25, currency="EUR"),
    ])
    provider = GcpCostProvider(client=fake, billing_table=TABLE)

    costs = provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 2))

    assert [(c.provider, c.service, c.amount, c.currency) for c in costs] == [
        ("gcp", "Compute Engine", 28.5, "USD"),
        ("gcp", "BigQuery", 12.25, "EUR"),
    ]
    sql = fake.queries[0]
    assert f"`{TABLE}`" in sql
    assert "BETWEEN DATE '2026-07-01' AND DATE '2026-07-02'" in sql
    assert "GROUP BY usage_date, service" in sql


def test_accepts_iso_string_dates_and_skips_zero_and_malformed():
    fake = FakeBQClient([
        bq_row("2026-07-01", "Cloud Run", 2.5),
        bq_row(date(2026, 7, 1), "Cloud Storage", 0.0),          # zero -> dropped
        SimpleNamespace(usage_date=date(2026, 7, 1)),            # malformed -> dropped
    ])
    provider = GcpCostProvider(client=fake, billing_table=TABLE)

    costs = provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 1))

    assert [(c.service, c.usage_date) for c in costs] == [("Cloud Run", date(2026, 7, 1))]


def test_unconfigured_raises_provider_not_configured():
    provider = GcpCostProvider(client=FakeBQClient([]), billing_table="")
    with pytest.raises(ProviderNotConfiguredError, match="GCP_BILLING_TABLE"):
        provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 2))


def test_suspicious_table_id_rejected():
    provider = GcpCostProvider(client=FakeBQClient([]), billing_table="tbl`; DROP x")
    with pytest.raises(CostProviderError, match="unexpected characters"):
        provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 2))


def test_query_errors_wrapped():
    provider = GcpCostProvider(client=ExplodingBQClient(), billing_table=TABLE)
    with pytest.raises(CostProviderError, match="permission denied"):
        provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 2))


def test_rejects_inverted_range():
    provider = GcpCostProvider(client=FakeBQClient([]), billing_table=TABLE)
    with pytest.raises(ValueError):
        provider.fetch_daily_costs(date(2026, 7, 2), date(2026, 7, 1))

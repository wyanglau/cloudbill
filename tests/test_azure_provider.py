from datetime import date
from types import SimpleNamespace

import pytest

pytest.importorskip(
    "azure.mgmt.costmanagement.models",
    reason="azure extras not installed (pip install 'cloudbill[azure]')",
)

from app.providers.azure import AzureCostProvider, _parse_usage_date
from app.providers.base import CostProviderError, ProviderNotConfiguredError

SUB = "00000000-0000-0000-0000-000000000000"


def column(name):
    return SimpleNamespace(name=name)


def fake_result(rows, columns=("Cost", "UsageDate", "ServiceName", "Currency"), next_link=None):
    return SimpleNamespace(
        columns=[column(c) for c in columns], rows=rows, next_link=next_link
    )


class FakeQueryOps:
    def __init__(self, result):
        self._result = result
        self.calls = []

    def usage(self, scope, parameters):
        self.calls.append((scope, parameters))
        return self._result


class FakeCMClient:
    def __init__(self, result):
        self.query = FakeQueryOps(result)


class ExplodingQueryOps:
    def usage(self, scope, parameters):
        raise RuntimeError("AuthorizationFailed")


def test_parses_rows_and_query_definition():
    result = fake_result([
        [22.05, 20260716, "Virtual Machines", "USD"],
        [9.10, "20260716", "Azure SQL Database", "USD"],
    ])
    client = FakeCMClient(result)
    provider = AzureCostProvider(client=client, subscription_id=SUB)

    costs = provider.fetch_daily_costs(date(2026, 7, 15), date(2026, 7, 16))

    assert [(c.provider, c.service, c.amount, c.usage_date) for c in costs] == [
        ("azure", "Virtual Machines", 22.05, date(2026, 7, 16)),
        ("azure", "Azure SQL Database", 9.10, date(2026, 7, 16)),
    ]
    scope, params = client.query.calls[0]
    assert scope == f"/subscriptions/{SUB}"
    assert params.timeframe == "Custom"
    assert params.dataset.granularity == "Daily"
    assert params.dataset.grouping[0].name == "ServiceName"


def test_skips_zero_and_malformed_rows():
    result = fake_result([
        [0.0, 20260716, "Blob Storage", "USD"],       # zero -> dropped
        ["not-a-number", 20260716, "Functions", "USD"],  # malformed -> dropped
        [1.25, 20260716, "Azure Functions", "USD"],
    ])
    provider = AzureCostProvider(client=FakeCMClient(result), subscription_id=SUB)

    costs = provider.fetch_daily_costs(date(2026, 7, 16), date(2026, 7, 16))

    assert [c.service for c in costs] == ["Azure Functions"]


def test_missing_currency_column_defaults_to_usd():
    result = fake_result(
        [[5.0, 20260716, "Virtual Machines"]],
        columns=("Cost", "UsageDate", "ServiceName"),
    )
    provider = AzureCostProvider(client=FakeCMClient(result), subscription_id=SUB)
    costs = provider.fetch_daily_costs(date(2026, 7, 16), date(2026, 7, 16))
    assert costs[0].currency == "USD"


def test_unexpected_columns_raise():
    result = fake_result([[1.0]], columns=("Weird", "Columns"))
    provider = AzureCostProvider(client=FakeCMClient(result), subscription_id=SUB)
    with pytest.raises(CostProviderError, match="Unexpected Azure query columns"):
        provider.fetch_daily_costs(date(2026, 7, 16), date(2026, 7, 16))


def test_unconfigured_raises_provider_not_configured():
    provider = AzureCostProvider(client=FakeCMClient(fake_result([])), subscription_id="")
    with pytest.raises(ProviderNotConfiguredError, match="AZURE_SUBSCRIPTION_ID"):
        provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 2))


def test_query_errors_wrapped():
    client = FakeCMClient(fake_result([]))
    client.query = ExplodingQueryOps()
    provider = AzureCostProvider(client=client, subscription_id=SUB)
    with pytest.raises(CostProviderError, match="AuthorizationFailed"):
        provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 2))


def test_usage_date_formats():
    assert _parse_usage_date(20260716) == date(2026, 7, 16)
    assert _parse_usage_date("20260716") == date(2026, 7, 16)
    assert _parse_usage_date("2026-07-16T00:00:00") == date(2026, 7, 16)

from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.db.models import CostRecord
from app.providers.demo import CATALOGS, SPIKES, DemoCostProvider
from app.providers.gcp import GcpCostProvider
from app.providers.registry import get_provider, provider_status
from app.services.demo import DemoModeDisabledError, reset_demo_data, seed_demo_data


def test_demo_provider_is_deterministic():
    provider = DemoCostProvider("aws")
    window = (date(2026, 7, 1), date(2026, 7, 10))
    assert provider.fetch_daily_costs(*window) == provider.fetch_daily_costs(*window)


def test_demo_provider_covers_catalog_services():
    provider = DemoCostProvider("gcp")
    costs = provider.fetch_daily_costs(date(2026, 7, 1), date(2026, 7, 3))
    services = {c.service for c in costs}
    assert services == set(CATALOGS["gcp"])
    assert len(costs) == 3 * len(CATALOGS["gcp"])


def test_demo_provider_includes_recent_spike():
    spike = SPIKES["aws"]
    spike_day = date.today() - timedelta(days=spike.days_ago)
    provider = DemoCostProvider("aws")
    costs = provider.fetch_daily_costs(spike_day - timedelta(days=1), spike_day)
    by_day = {c.usage_date: c.amount for c in costs if c.service == spike.service}
    assert by_day[spike_day] / by_day[spike_day - timedelta(days=1)] > 1.2


def test_demo_provider_rejects_unknown_name():
    with pytest.raises(ValueError):
        DemoCostProvider("oracle")


def test_registry_returns_live_provider_by_default():
    assert isinstance(get_provider("gcp"), GcpCostProvider)


def test_registry_returns_demo_provider_in_demo_mode(demo_mode):
    provider = get_provider("gcp")
    assert isinstance(provider, DemoCostProvider)
    assert provider.name == "gcp"


def test_provider_status_live_vs_demo():
    assert provider_status("aws") == {
        "name": "aws", "mode": "live", "implemented": True, "status": "ready",
    }
    # gcp/azure are implemented but unconfigured in the test environment
    assert provider_status("gcp")["status"] == "needs_config"
    assert provider_status("azure")["status"] == "needs_config"


def test_provider_status_all_ready_in_demo_mode(demo_mode):
    for name in ("aws", "gcp", "azure"):
        status = provider_status(name)
        assert status["mode"] == "demo"
        assert status["status"] == "ready"


def test_seed_demo_data_populates_all_providers(db):
    result = seed_demo_data(db)

    providers = set(db.execute(select(CostRecord.provider).distinct()).scalars())
    assert providers == {"aws", "gcp", "azure"}
    assert result.records_upserted > 0
    assert result.anomalies_detected >= 3  # one scripted spike per provider


def test_seed_demo_data_is_idempotent(db):
    seed_demo_data(db)
    second = seed_demo_data(db)
    assert second.records_upserted == 0
    assert second.anomalies_detected == 0


def test_reset_requires_demo_mode(db):
    with pytest.raises(DemoModeDisabledError):
        reset_demo_data(db)


def test_reset_wipes_and_reseeds(db, demo_mode):
    seed_demo_data(db)
    result = reset_demo_data(db)
    assert result.records_upserted > 0
    assert db.execute(select(CostRecord)).scalars().first() is not None

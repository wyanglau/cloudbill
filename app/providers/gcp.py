"""GCP Billing provider — stub.

TODO(gcp): implement using the Cloud Billing BigQuery export (the Cloud Billing API does
not expose per-service daily cost directly). Plan:
  1. Require env: GCP_BILLING_PROJECT, GCP_BILLING_DATASET (BigQuery billing export).
  2. Query per-day, per-service SUM(cost) via google-cloud-bigquery (read-only scope).
  3. Map rows to DailyServiceCost(provider="gcp", ...) and register real class in registry.
"""

from datetime import date

from app.providers.base import CostProvider, DailyServiceCost, ProviderNotConfiguredError


class GcpCostProvider(CostProvider):
    name = "gcp"

    def fetch_daily_costs(self, start: date, end: date) -> tuple[DailyServiceCost, ...]:
        raise ProviderNotConfiguredError(
            "GCP billing integration is not implemented yet. "
            "See the TODO in app/providers/gcp.py for the implementation plan."
        )

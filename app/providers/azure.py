"""Azure Cost Management provider — stub.

TODO(azure): implement using the Cost Management Query API. Plan:
  1. Require env: AZURE_SUBSCRIPTION_ID + service-principal creds (Cost Management Reader).
  2. POST /providers/Microsoft.CostManagement/query with Daily granularity grouped by
     ServiceName via azure-mgmt-costmanagement (read-only role).
  3. Map rows to DailyServiceCost(provider="azure", ...) and register in registry.
"""

from datetime import date

from app.providers.base import CostProvider, DailyServiceCost, ProviderNotConfiguredError


class AzureCostProvider(CostProvider):
    name = "azure"

    def fetch_daily_costs(self, start: date, end: date) -> tuple[DailyServiceCost, ...]:
        raise ProviderNotConfiguredError(
            "Azure billing integration is not implemented yet. "
            "See the TODO in app/providers/azure.py for the implementation plan."
        )

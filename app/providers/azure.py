"""Azure cost provider via the Cost Management Query API.

Queries ActualCost at Daily granularity grouped by ServiceName for one
subscription. Configure

    AZURE_SUBSCRIPTION_ID=<subscription guid>

Auth uses DefaultAzureCredential (service principal env vars, managed identity,
or `az login`); the Cost Management Reader role is sufficient (read-only).
TODO(azure): follow `next_link` pagination for very large result sets.
"""

import logging
from datetime import date, datetime, time
from typing import Any

from app.config import get_settings
from app.providers.base import (
    CostProvider,
    CostProviderError,
    DailyServiceCost,
    ProviderNotConfiguredError,
)

logger = logging.getLogger(__name__)

_COST_COLUMN = "Cost"  # matches the aggregation name below


def _build_default_client() -> Any:
    try:
        from azure.identity import DefaultAzureCredential
        from azure.mgmt.costmanagement import CostManagementClient
    except ImportError as exc:
        raise ProviderNotConfiguredError(
            "Azure support requires azure-identity and azure-mgmt-costmanagement. "
            "Install them with: pip install 'cloudbill[azure]'"
        ) from exc
    return CostManagementClient(credential=DefaultAzureCredential())


def _build_query_definition(start: date, end: date) -> Any:
    from azure.mgmt.costmanagement.models import (
        QueryAggregation,
        QueryDataset,
        QueryDefinition,
        QueryGrouping,
        QueryTimePeriod,
    )

    return QueryDefinition(
        type="ActualCost",
        timeframe="Custom",
        time_period=QueryTimePeriod(
            from_property=datetime.combine(start, time.min),
            to=datetime.combine(end, time.max),
        ),
        dataset=QueryDataset(
            granularity="Daily",
            aggregation={_COST_COLUMN: QueryAggregation(name=_COST_COLUMN, function="Sum")},
            grouping=[QueryGrouping(type="Dimension", name="ServiceName")],
        ),
    )


class AzureCostProvider(CostProvider):
    name = "azure"

    def __init__(self, client: Any = None, subscription_id: str | None = None) -> None:
        self._client = client
        self._subscription_id = (
            subscription_id
            if subscription_id is not None
            else get_settings().azure_subscription_id
        )

    def fetch_daily_costs(self, start: date, end: date) -> tuple[DailyServiceCost, ...]:
        if start > end:
            raise ValueError(f"start ({start}) must be on or before end ({end})")
        if not self._subscription_id:
            raise ProviderNotConfiguredError(
                "Azure billing integration is not configured. Set AZURE_SUBSCRIPTION_ID "
                "(plus service-principal credentials for DefaultAzureCredential)."
            )

        client = self._client if self._client is not None else _build_default_client()
        scope = f"/subscriptions/{self._subscription_id}"
        try:
            result = client.query.usage(scope=scope, parameters=_build_query_definition(start, end))
        except ProviderNotConfiguredError:
            raise
        except Exception as exc:  # azure-core raises many subclasses; all terminal here
            raise CostProviderError(f"Azure Cost Management query failed: {exc}") from exc

        if getattr(result, "next_link", None):
            logger.warning(
                "Azure cost query returned more than one page; only the first page "
                "was ingested (pagination TODO)."
            )
        return self._parse_result(result)

    def _parse_result(self, result: Any) -> tuple[DailyServiceCost, ...]:
        columns = [str(getattr(col, "name", "")) for col in (result.columns or [])]
        try:
            cost_i = columns.index(_COST_COLUMN)
            date_i = columns.index("UsageDate")
            service_i = columns.index("ServiceName")
        except ValueError as exc:
            raise CostProviderError(
                f"Unexpected Azure query columns: {columns!r}"
            ) from exc
        currency_i = columns.index("Currency") if "Currency" in columns else None

        parsed: list[DailyServiceCost] = []
        for row in result.rows or []:
            cost = self._parse_row(row, cost_i, date_i, service_i, currency_i)
            if cost is not None:
                parsed.append(cost)
        return tuple(parsed)

    def _parse_row(
        self, row: Any, cost_i: int, date_i: int, service_i: int, currency_i: int | None
    ) -> DailyServiceCost | None:
        try:
            amount = float(row[cost_i])
            day = _parse_usage_date(row[date_i])
            service = str(row[service_i])
            currency = str(row[currency_i]) if currency_i is not None else "USD"
        except (IndexError, TypeError, ValueError):
            logger.warning("Skipping malformed Azure cost row: %r", row)
            return None
        if amount == 0:
            return None
        return DailyServiceCost(
            provider=self.name, service=service, usage_date=day,
            amount=amount, currency=currency,
        )


def _parse_usage_date(value: Any) -> date:
    """Azure returns UsageDate as an int/str like 20260716 (sometimes ISO)."""
    text = str(value).strip()
    if text.isdigit() and len(text) == 8:
        return date(int(text[:4]), int(text[4:6]), int(text[6:8]))
    return date.fromisoformat(text[:10])

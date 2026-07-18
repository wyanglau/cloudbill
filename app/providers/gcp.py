"""GCP billing provider via the BigQuery billing export.

The Cloud Billing API does not expose per-service daily costs, so this reads
Google's recommended path: the standard usage-cost BigQuery export. Configure

    GCP_BILLING_TABLE=<project>.<dataset>.gcp_billing_export_v1_XXXXXX

Auth uses Application Default Credentials; read-only BigQuery access suffices.
TODO(gcp): net out promotional credits (UNNEST(credits)) if gross cost misleads.
"""

import logging
import re
from datetime import date
from typing import Any

from app.config import get_settings
from app.providers.base import (
    CostProvider,
    CostProviderError,
    DailyServiceCost,
    ProviderNotConfiguredError,
)

logger = logging.getLogger(__name__)

# Table id comes from env; this guard keeps it a plain identifier (no backticks
# or whitespace) so it is safe to interpolate into the query below.
_TABLE_ID_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")

# Dates are interpolated from datetime.date objects (isoformat), never raw input.
_QUERY_TEMPLATE = """\
SELECT
  DATE(usage_start_time) AS usage_date,
  service.description AS service,
  ANY_VALUE(currency) AS currency,
  SUM(cost) AS amount
FROM `{table}`
WHERE DATE(usage_start_time) BETWEEN DATE '{start}' AND DATE '{end}'
GROUP BY usage_date, service
ORDER BY usage_date, service
"""


def _build_default_client() -> Any:
    try:
        from google.cloud import bigquery
    except ImportError as exc:
        raise ProviderNotConfiguredError(
            "GCP support requires google-cloud-bigquery. "
            "Install it with: pip install 'cloudbill[gcp]'"
        ) from exc
    return bigquery.Client()


class GcpCostProvider(CostProvider):
    name = "gcp"

    def __init__(self, client: Any = None, billing_table: str | None = None) -> None:
        self._client = client
        self._table = (
            billing_table if billing_table is not None else get_settings().gcp_billing_table
        )

    def fetch_daily_costs(self, start: date, end: date) -> tuple[DailyServiceCost, ...]:
        if start > end:
            raise ValueError(f"start ({start}) must be on or before end ({end})")
        if not self._table:
            raise ProviderNotConfiguredError(
                "GCP billing integration is not configured. Set GCP_BILLING_TABLE to "
                "your BigQuery billing export table (project.dataset.table)."
            )
        if not _TABLE_ID_RE.match(self._table):
            raise CostProviderError(
                f"GCP_BILLING_TABLE contains unexpected characters: {self._table!r}"
            )

        client = self._client if self._client is not None else _build_default_client()
        query = _QUERY_TEMPLATE.format(
            table=self._table, start=start.isoformat(), end=end.isoformat()
        )
        try:
            rows = list(client.query(query).result())
        except Exception as exc:  # google-cloud raises many subclasses; all terminal here
            raise CostProviderError(f"BigQuery billing query failed: {exc}") from exc

        parsed = (self._parse_row(row) for row in rows)
        return tuple(cost for cost in parsed if cost is not None)

    def _parse_row(self, row: Any) -> DailyServiceCost | None:
        try:
            day = row.usage_date
            if not isinstance(day, date):
                day = date.fromisoformat(str(day))
            service = str(row.service)
            amount = float(row.amount)
            currency = str(row.currency or "USD")
        except (AttributeError, TypeError, ValueError):
            logger.warning("Skipping malformed billing-export row: %r", row)
            return None
        if amount == 0:
            return None
        return DailyServiceCost(
            provider=self.name, service=service, usage_date=day,
            amount=amount, currency=currency,
        )

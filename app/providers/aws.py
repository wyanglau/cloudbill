"""AWS Cost Explorer provider (read-only: ce:GetCostAndUsage)."""

import logging
from datetime import date, timedelta
from typing import Any

from app.config import get_settings
from app.providers.base import CostProvider, CostProviderError, DailyServiceCost

logger = logging.getLogger(__name__)

_METRIC = "UnblendedCost"


def _build_default_client(region: str) -> Any:
    import boto3

    return boto3.client("ce", region_name=region)


class AwsCostProvider(CostProvider):
    name = "aws"

    def __init__(self, client: Any = None, region: str | None = None) -> None:
        resolved_region = region or get_settings().aws_region
        self._client = client if client is not None else _build_default_client(resolved_region)

    def fetch_daily_costs(self, start: date, end: date) -> tuple[DailyServiceCost, ...]:
        if start > end:
            raise ValueError(f"start ({start}) must be on or before end ({end})")

        collected: list[DailyServiceCost] = []
        next_token: str | None = None
        while True:
            page = self._request_page(start, end, next_token)
            collected.extend(self._parse_page(page))
            next_token = page.get("NextPageToken")
            if not next_token:
                break
        return tuple(collected)

    def _request_page(self, start: date, end: date, token: str | None) -> dict[str, Any]:
        params: dict[str, Any] = {
            "TimePeriod": {
                "Start": start.isoformat(),
                # Cost Explorer treats End as exclusive; +1 day makes `end` inclusive.
                "End": (end + timedelta(days=1)).isoformat(),
            },
            "Granularity": "DAILY",
            "Metrics": [_METRIC],
            "GroupBy": [{"Type": "DIMENSION", "Key": "SERVICE"}],
        }
        if token:
            params["NextPageToken"] = token
        try:
            return self._client.get_cost_and_usage(**params)
        except Exception as exc:  # botocore raises many subclasses; all are terminal here
            raise CostProviderError(f"AWS Cost Explorer request failed: {exc}") from exc

    def _parse_page(self, page: dict[str, Any]) -> tuple[DailyServiceCost, ...]:
        parsed: list[DailyServiceCost] = []
        for bucket in page.get("ResultsByTime", []):
            day = self._parse_bucket_date(bucket)
            if day is None:
                continue
            for group in bucket.get("Groups", []):
                cost = self._parse_group(day, group)
                if cost is not None:
                    parsed.append(cost)
        return tuple(parsed)

    def _parse_bucket_date(self, bucket: dict[str, Any]) -> date | None:
        raw = bucket.get("TimePeriod", {}).get("Start")
        try:
            return date.fromisoformat(raw)
        except (TypeError, ValueError):
            logger.warning("Skipping Cost Explorer bucket with bad TimePeriod: %r", raw)
            return None

    def _parse_group(self, day: date, group: dict[str, Any]) -> DailyServiceCost | None:
        keys = group.get("Keys") or []
        metric = group.get("Metrics", {}).get(_METRIC, {})
        try:
            service = str(keys[0])
            amount = float(metric["Amount"])
        except (IndexError, KeyError, TypeError, ValueError):
            logger.warning("Skipping malformed Cost Explorer group for %s: %r", day, group)
            return None
        if amount == 0:
            return None
        return DailyServiceCost(
            provider=self.name,
            service=service,
            usage_date=day,
            amount=amount,
            currency=str(metric.get("Unit", "USD")),
        )

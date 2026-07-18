"""Provider abstraction: every cloud billing source implements CostProvider."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


class CostProviderError(Exception):
    """A provider API call failed (network, auth, throttling, malformed response)."""


class ProviderNotConfiguredError(CostProviderError):
    """The provider integration is not implemented/configured yet."""


class UnknownProviderError(Exception):
    """Requested provider name is not registered."""


@dataclass(frozen=True)
class DailyServiceCost:
    """Spend for one service on one calendar day. Immutable."""

    provider: str
    service: str
    usage_date: date
    amount: float
    currency: str = "USD"


class CostProvider(ABC):
    """Read-only source of daily per-service costs.

    Implementations must never call mutating cloud APIs.
    """

    name: str = "abstract"

    @abstractmethod
    def fetch_daily_costs(self, start: date, end: date) -> tuple[DailyServiceCost, ...]:
        """Return per-service daily costs for [start, end] inclusive."""
        raise NotImplementedError

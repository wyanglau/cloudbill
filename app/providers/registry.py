"""Provider registry: name -> CostProvider factory (demo-aware)."""

from collections.abc import Callable

from app.config import get_settings
from app.providers.aws import AwsCostProvider
from app.providers.azure import AzureCostProvider
from app.providers.base import CostProvider, UnknownProviderError
from app.providers.demo import DemoCostProvider
from app.providers.gcp import GcpCostProvider

_FACTORIES: dict[str, Callable[[], CostProvider]] = {
    "aws": AwsCostProvider,
    "gcp": GcpCostProvider,
    "azure": AzureCostProvider,
}

# Providers with a real (non-stub) live integration.
LIVE_IMPLEMENTED: frozenset[str] = frozenset({"aws"})

SUPPORTED_PROVIDERS: tuple[str, ...] = tuple(sorted(_FACTORIES))


def get_provider(name: str) -> CostProvider:
    normalized = name.strip().lower()
    if normalized not in _FACTORIES:
        raise UnknownProviderError(
            f"Unknown provider '{name}'. Supported: {', '.join(SUPPORTED_PROVIDERS)}"
        )
    if get_settings().demo_mode:
        return DemoCostProvider(normalized)
    return _FACTORIES[normalized]()


def provider_status(name: str) -> dict:
    """UI-facing status for one provider."""
    demo = get_settings().demo_mode
    implemented = name in LIVE_IMPLEMENTED
    if demo:
        status = "ready"
    elif implemented:
        status = "ready"
    else:
        status = "not_implemented"
    return {
        "name": name,
        "mode": "demo" if demo else "live",
        "implemented": implemented,
        "status": status,
    }

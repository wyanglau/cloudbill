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


def _is_configured(name: str) -> bool:
    settings = get_settings()
    if name == "aws":
        # boto3 resolves credentials via its default chain; not cheaply verifiable here
        return True
    if name == "gcp":
        return bool(settings.gcp_billing_table)
    if name == "azure":
        return bool(settings.azure_subscription_id)
    return False


def provider_status(name: str) -> dict:
    """UI-facing status for one provider. All three have live integrations now;
    gcp/azure report needs_config until their env vars are set."""
    demo = get_settings().demo_mode
    return {
        "name": name,
        "mode": "demo" if demo else "live",
        "implemented": True,
        "status": "ready" if demo or _is_configured(name) else "needs_config",
    }

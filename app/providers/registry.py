"""Provider registry: name -> CostProvider factory."""

from collections.abc import Callable

from app.providers.aws import AwsCostProvider
from app.providers.azure import AzureCostProvider
from app.providers.base import CostProvider, UnknownProviderError
from app.providers.gcp import GcpCostProvider

_FACTORIES: dict[str, Callable[[], CostProvider]] = {
    "aws": AwsCostProvider,
    "gcp": GcpCostProvider,
    "azure": AzureCostProvider,
}

SUPPORTED_PROVIDERS: tuple[str, ...] = tuple(sorted(_FACTORIES))


def get_provider(name: str) -> CostProvider:
    normalized = name.strip().lower()
    factory = _FACTORIES.get(normalized)
    if factory is None:
        raise UnknownProviderError(
            f"Unknown provider '{name}'. Supported: {', '.join(SUPPORTED_PROVIDERS)}"
        )
    return factory()

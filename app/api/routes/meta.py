"""App metadata + provider status for the webapp shell."""

from fastapi import APIRouter

from app.api.schemas import ApiResponse, ok
from app.config import get_settings
from app.providers.registry import SUPPORTED_PROVIDERS, provider_status

router = APIRouter(tags=["meta"])


@router.get("/meta", response_model=ApiResponse)
def meta() -> ApiResponse:
    settings = get_settings()
    return ok(
        {
            "app": "CloudBill",
            "version": "0.2.0",
            "demo_mode": settings.demo_mode,
            "ai_enabled": bool(settings.anthropic_api_key),
            "providers": list(SUPPORTED_PROVIDERS),
        }
    )


@router.get("/providers", response_model=ApiResponse)
def providers() -> ApiResponse:
    return ok([provider_status(name) for name in SUPPORTED_PROVIDERS])

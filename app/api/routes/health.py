from fastapi import APIRouter

from app.api.schemas import ApiResponse, ok

router = APIRouter(tags=["health"])


@router.get("/health", response_model=ApiResponse)
def health() -> ApiResponse:
    return ok({"status": "ok"})

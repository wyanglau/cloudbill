"""Demo-mode operations (guarded: 403 unless DEMO_MODE=true)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import ApiResponse, ok
from app.db.session import get_db
from app.services.demo import reset_demo_data

router = APIRouter(tags=["demo"])


@router.post("/demo/reset", response_model=ApiResponse)
def demo_reset(db: Session = Depends(get_db)) -> ApiResponse:
    result = reset_demo_data(db)  # DemoModeDisabledError -> 403 via handler
    return ok(
        {
            "providers": list(result.providers),
            "records_upserted": result.records_upserted,
            "anomalies_detected": result.anomalies_detected,
        }
    )

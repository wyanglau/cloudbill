from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.schemas import ApiResponse, ok
from app.db.session import get_db
from app.providers.registry import get_provider
from app.services.ingestion import ingest_costs

router = APIRouter(tags=["ingest"])


@router.post("/ingest/{provider_name}", response_model=ApiResponse)
def run_ingest(
    provider_name: str,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> ApiResponse:
    provider = get_provider(provider_name)  # UnknownProviderError -> 404 via handler
    end = date.today()
    start = end - timedelta(days=days)
    result = ingest_costs(db, provider, start, end)
    return ok(
        {
            "provider": result.provider,
            "start": result.start.isoformat(),
            "end": result.end.isoformat(),
            "records_upserted": result.records_upserted,
            "anomalies_detected": result.anomalies_detected,
        }
    )

from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import ApiResponse, ok
from app.db.models import AnomalyRecord
from app.db.session import get_db

router = APIRouter(tags=["anomalies"])


@router.get("/anomalies", response_model=ApiResponse)
def list_anomalies(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> ApiResponse:
    since = date.today() - timedelta(days=days)
    rows = db.execute(
        select(AnomalyRecord)
        .where(AnomalyRecord.usage_date >= since)
        .order_by(AnomalyRecord.usage_date.desc(), AnomalyRecord.pct_change.desc())
    ).scalars().all()
    data = [
        {
            "date": row.usage_date.isoformat(),
            "provider": row.provider,
            "service": row.service,
            "previous_amount": round(float(row.previous_amount), 2),
            "current_amount": round(float(row.current_amount), 2),
            "pct_change": round(float(row.pct_change), 2),
        }
        for row in rows
    ]
    return ok(data, meta={"days": days, "count": len(data)})

"""Cost data endpoints backing the dashboard chart and summary tiles."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.schemas import ApiResponse, ok
from app.db.models import AnomalyRecord, CostRecord
from app.db.session import get_db

router = APIRouter(tags=["costs"])

TOP_SERVICES_LIMIT = 8


@router.get("/costs/daily", response_model=ApiResponse)
def daily_costs(
    days: int = Query(30, ge=1, le=365),
    provider: str | None = Query(None, max_length=32),
    db: Session = Depends(get_db),
) -> ApiResponse:
    since = date.today() - timedelta(days=days)
    stmt = (
        select(CostRecord)
        .where(CostRecord.usage_date >= since)
        .order_by(CostRecord.usage_date, CostRecord.provider, CostRecord.service)
    )
    if provider:
        stmt = stmt.where(CostRecord.provider == provider.strip().lower())
    rows = db.execute(stmt).scalars().all()
    data = [
        {
            "date": row.usage_date.isoformat(),
            "provider": row.provider,
            "service": row.service,
            "amount": round(float(row.amount), 4),
            "currency": row.currency,
        }
        for row in rows
    ]
    return ok(data, meta={"days": days, "count": len(data)})


@router.get("/costs/summary", response_model=ApiResponse)
def cost_summary(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> ApiResponse:
    since = date.today() - timedelta(days=days)

    total = db.execute(
        select(func.sum(CostRecord.amount)).where(CostRecord.usage_date >= since)
    ).scalar_one()

    by_provider = db.execute(
        select(CostRecord.provider, func.sum(CostRecord.amount))
        .where(CostRecord.usage_date >= since)
        .group_by(CostRecord.provider)
        .order_by(func.sum(CostRecord.amount).desc())
    ).all()

    top_services = db.execute(
        select(CostRecord.provider, CostRecord.service, func.sum(CostRecord.amount))
        .where(CostRecord.usage_date >= since)
        .group_by(CostRecord.provider, CostRecord.service)
        .order_by(func.sum(CostRecord.amount).desc())
        .limit(TOP_SERVICES_LIMIT)
    ).all()

    anomaly_count = db.execute(
        select(func.count(AnomalyRecord.id)).where(AnomalyRecord.usage_date >= since)
    ).scalar_one()

    return ok(
        {
            "total": round(float(total or 0.0), 2),
            "by_provider": [
                {"provider": p, "total": round(float(t), 2)} for p, t in by_provider
            ],
            "top_services": [
                {"provider": p, "service": s, "total": round(float(t), 2)}
                for p, s, t in top_services
            ],
            "anomaly_count": int(anomaly_count),
        },
        meta={"days": days},
    )

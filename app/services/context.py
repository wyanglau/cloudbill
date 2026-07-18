"""Builds the plain-text billing context handed to Claude (and to fallbacks)."""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import AnomalyRecord, CostRecord

TOP_SERVICES_LIMIT = 10
RECENT_ANOMALIES_LIMIT = 10


def build_billing_context(db: Session, lookback_days: int = 30, today: date | None = None) -> str:
    today = today or date.today()
    since = today - timedelta(days=lookback_days)

    provider_totals = db.execute(
        select(CostRecord.provider, func.sum(CostRecord.amount))
        .where(CostRecord.usage_date >= since)
        .group_by(CostRecord.provider)
        .order_by(func.sum(CostRecord.amount).desc())
    ).all()

    if not provider_totals:
        return "No cost data has been ingested yet."

    top_services = db.execute(
        select(CostRecord.provider, CostRecord.service, func.sum(CostRecord.amount))
        .where(CostRecord.usage_date >= since)
        .group_by(CostRecord.provider, CostRecord.service)
        .order_by(func.sum(CostRecord.amount).desc())
        .limit(TOP_SERVICES_LIMIT)
    ).all()

    week_end = today - timedelta(days=1)
    week_start = week_end - timedelta(days=6)
    prev_end = week_start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=6)
    current_week = _total_between(db, week_start, week_end)
    previous_week = _total_between(db, prev_start, prev_end)

    anomalies = db.execute(
        select(AnomalyRecord)
        .where(AnomalyRecord.usage_date >= since)
        .order_by(AnomalyRecord.usage_date.desc(), AnomalyRecord.pct_change.desc())
        .limit(RECENT_ANOMALIES_LIMIT)
    ).scalars().all()

    lines = [f"Billing data for the last {lookback_days} days ({since} to {today}).", ""]
    lines.append("Total spend by provider:")
    lines.extend(f"- {provider}: ${total:,.2f}" for provider, total in provider_totals)

    lines.append("")
    lines.append("Top services by spend:")
    lines.extend(
        f"- {provider} / {service}: ${total:,.2f}"
        for provider, service, total in top_services
    )

    lines.append("")
    if previous_week > 0:
        week_pct = (current_week - previous_week) / previous_week * 100.0
        lines.append(
            f"Last 7 full days ({week_start} to {week_end}): ${current_week:,.2f}, "
            f"previous 7 days: ${previous_week:,.2f} ({week_pct:+.1f}%)."
        )
    else:
        lines.append(
            f"Last 7 full days ({week_start} to {week_end}): ${current_week:,.2f}; "
            "no spend recorded in the 7 days before that."
        )

    lines.append("")
    lines.append("Detected anomalies (day-over-day spikes):")
    if anomalies:
        lines.extend(
            f"- {a.usage_date} {a.provider} / {a.service}: "
            f"${a.previous_amount:,.2f} -> ${a.current_amount:,.2f} ({a.pct_change:+.1f}%)"
            for a in anomalies
        )
    else:
        lines.append("- None detected.")

    return "\n".join(lines)


def _total_between(db: Session, start: date, end: date) -> float:
    total = db.execute(
        select(func.sum(CostRecord.amount)).where(
            CostRecord.usage_date >= start, CostRecord.usage_date <= end
        )
    ).scalar_one()
    return float(total or 0.0)

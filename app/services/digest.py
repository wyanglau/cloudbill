"""Weekly digest: top cost drivers, week-over-week changes, recommendations."""

import json
from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import AnomalyRecord, CostRecord
from app.services.ai_client import AIClient

TOP_DRIVERS_LIMIT = 5
BIGGEST_CHANGES_LIMIT = 5

DIGEST_SYSTEM_PROMPT = (
    "You are CloudBill, writing a weekly cloud-cost digest email for a small business "
    "owner. Using ONLY the JSON data provided, write a short plain-English digest with "
    "three sections: Summary, What changed, Recommendations. Quote dollar figures with "
    "two decimals. Keep it under 250 words. Never invent numbers."
)


@dataclass(frozen=True)
class ServiceSpend:
    provider: str
    service: str
    amount: float


@dataclass(frozen=True)
class ServiceChange:
    provider: str
    service: str
    current: float
    previous: float
    delta: float
    pct_change: float | None  # None when there was no spend the previous week


@dataclass(frozen=True)
class WeeklyDigest:
    period_start: date
    period_end: date
    previous_start: date
    previous_end: date
    total_current: float
    total_previous: float
    pct_change: float | None
    top_drivers: tuple[ServiceSpend, ...]
    biggest_changes: tuple[ServiceChange, ...]
    anomaly_count: int
    narrative: str

    def to_dict(self) -> dict:
        payload = asdict(self)
        for key in ("period_start", "period_end", "previous_start", "previous_end"):
            payload[key] = payload[key].isoformat()
        # asdict preserves tuple containers; JSON payloads want lists
        payload["top_drivers"] = list(payload["top_drivers"])
        payload["biggest_changes"] = list(payload["biggest_changes"])
        return payload


def compute_weekly_digest(db: Session, today: date | None = None) -> WeeklyDigest:
    """Compare the last 7 full days against the 7 days before. Narrative left empty."""
    today = today or date.today()
    period_end = today - timedelta(days=1)
    period_start = period_end - timedelta(days=6)
    previous_end = period_start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=6)

    current = _totals_by_service(db, period_start, period_end)
    previous = _totals_by_service(db, previous_start, previous_end)

    total_current = round(sum(current.values()), 6)
    total_previous = round(sum(previous.values()), 6)
    pct_change = (
        round((total_current - total_previous) / total_previous * 100.0, 2)
        if total_previous > 0
        else None
    )

    top_drivers = tuple(
        ServiceSpend(provider=p, service=s, amount=round(amount, 6))
        for (p, s), amount in sorted(current.items(), key=lambda kv: kv[1], reverse=True)[
            :TOP_DRIVERS_LIMIT
        ]
    )

    changes = []
    for key in set(current) | set(previous):
        cur, prev = current.get(key, 0.0), previous.get(key, 0.0)
        delta = cur - prev
        changes.append(
            ServiceChange(
                provider=key[0],
                service=key[1],
                current=round(cur, 6),
                previous=round(prev, 6),
                delta=round(delta, 6),
                pct_change=round(delta / prev * 100.0, 2) if prev > 0 else None,
            )
        )
    biggest_changes = tuple(
        sorted(changes, key=lambda c: abs(c.delta), reverse=True)[:BIGGEST_CHANGES_LIMIT]
    )

    anomaly_count = db.execute(
        select(func.count(AnomalyRecord.id)).where(
            AnomalyRecord.usage_date >= period_start,
            AnomalyRecord.usage_date <= period_end,
        )
    ).scalar_one()

    return WeeklyDigest(
        period_start=period_start,
        period_end=period_end,
        previous_start=previous_start,
        previous_end=previous_end,
        total_current=total_current,
        total_previous=total_previous,
        pct_change=pct_change,
        top_drivers=top_drivers,
        biggest_changes=biggest_changes,
        anomaly_count=int(anomaly_count),
        narrative="",
    )


def generate_weekly_digest(
    db: Session, ai: AIClient | None, today: date | None = None
) -> WeeklyDigest:
    digest = compute_weekly_digest(db, today=today)
    if ai is None:
        return replace(digest, narrative=_fallback_narrative(digest))
    data_json = json.dumps({k: v for k, v in digest.to_dict().items() if k != "narrative"})
    narrative = ai.complete(DIGEST_SYSTEM_PROMPT, f"Weekly cost data:\n{data_json}")
    return replace(digest, narrative=narrative)


def _totals_by_service(db: Session, start: date, end: date) -> dict[tuple[str, str], float]:
    rows = db.execute(
        select(CostRecord.provider, CostRecord.service, func.sum(CostRecord.amount))
        .where(CostRecord.usage_date >= start, CostRecord.usage_date <= end)
        .group_by(CostRecord.provider, CostRecord.service)
    ).all()
    return {(provider, service): float(total) for provider, service, total in rows}


def _fallback_narrative(digest: WeeklyDigest) -> str:
    if digest.total_current == 0 and digest.total_previous == 0:
        return (
            f"Weekly digest for {digest.period_start} to {digest.period_end}: "
            "no cost data recorded. Ingest provider data or run the demo seed."
        )

    if digest.pct_change is None:
        trend = "no spend was recorded the week before"
    elif digest.pct_change >= 0:
        trend = f"up {digest.pct_change:.1f}% from ${digest.total_previous:,.2f} the week before"
    else:
        trend = f"down {abs(digest.pct_change):.1f}% from ${digest.total_previous:,.2f} the week before"

    lines = [
        f"Weekly digest for {digest.period_start} to {digest.period_end}.",
        f"Total spend: ${digest.total_current:,.2f} ({trend}).",
        "",
        "Top cost drivers:",
    ]
    lines.extend(
        f"- {d.provider} / {d.service}: ${d.amount:,.2f}" for d in digest.top_drivers
    )
    lines.append("")
    lines.append("Biggest week-over-week changes:")
    for c in digest.biggest_changes:
        pct = f" ({c.pct_change:+.1f}%)" if c.pct_change is not None else " (new spend)"
        lines.append(
            f"- {c.provider} / {c.service}: ${c.previous:,.2f} -> ${c.current:,.2f}{pct}"
        )
    lines.append("")
    lines.append(f"Anomalies flagged this period: {digest.anomaly_count}.")
    lines.append(
        "Recommendations: review the top drivers above, investigate any flagged "
        "anomalies, and consider rightsizing or committed-use pricing for steady "
        "high-spend services. (Set ANTHROPIC_API_KEY for tailored AI recommendations.)"
    )
    return "\n".join(lines)

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_db_health
from app.models.entities import (
    AuditEvent,
    Opportunity,
    OpportunityReport,
    SourceSyncRun,
    User,
)
from app.schemas.productivity import AdminReviewActionRequest


def get_integrations_status() -> dict:
    settings = get_settings()
    db_ok, db_dialect = check_db_health()
    return {
        "database": {"connected": db_ok, "dialect": db_dialect},
        "worker": {
            "mode": "celery_redis" if settings.redis_url else "in_process_fallback",
            "redis_configured": bool(settings.redis_url),
        },
        "integrations": [
            {
                "key": "hackalendar",
                "name": "Hackalendar Public JSON Feed",
                "connected": settings.hackalendar_enabled,
                "status": "Available" if settings.hackalendar_enabled else "Disabled",
                "requirements": "Public API (no key required). Configure HACKALENDAR_ENABLED=true.",
            },
            {
                "key": "brabble",
                "name": "Brabble Listings API",
                "connected": bool(settings.brabble_api_key),
                "status": "Connected" if settings.brabble_api_key else "Setup required",
                "requirements": "Set BRABBLE_API_KEY in server .env (1,000 req/day free tier).",
            },
            {
                "key": "ai_provider",
                "name": f"AI Assistant Provider ({settings.ai_provider})",
                "connected": settings.is_ai_configured,
                "status": (
                    f"Connected ({settings.ai_provider})"
                    if settings.is_ai_configured
                    else "Not connected (deterministic fallback active)"
                ),
                "requirements": (
                    "Set AI_PROVIDER=openai + OPENAI_API_KEY or AI_PROVIDER=gemini + "
                    "GEMINI_API_KEY in server .env."
                ),
            },
            {
                "key": "smtp",
                "name": "Email Notifications (SMTP)",
                "connected": settings.is_email_configured,
                "status": "Connected" if settings.is_email_configured else "Not connected",
                "requirements": (
                    "Set SMTP_HOST and SMTP_FROM in server .env to enable email digests."
                ),
            },
            {
                "key": "gmail",
                "name": "Gmail Capture Integration",
                "connected": bool(settings.google_client_id and settings.google_client_secret),
                "status": (
                    "OAuth configured"
                    if settings.google_client_id and settings.google_client_secret
                    else "Not connected (setup required)"
                ),
                "requirements": (
                    "Requires GOOGLE_CLIENT_ID & GOOGLE_CLIENT_SECRET OAuth consent. "
                    "Use Manual Inbox Paste meanwhile; passwords are never requested."
                ),
            },
            {
                "key": "outlook",
                "name": "Outlook / Microsoft Graph Capture",
                "connected": bool(
                    settings.microsoft_client_id and settings.microsoft_client_secret
                ),
                "status": (
                    "OAuth configured"
                    if settings.microsoft_client_id and settings.microsoft_client_secret
                    else "Not connected (setup required)"
                ),
                "requirements": (
                    "Requires MICROSOFT_CLIENT_ID & MICROSOFT_CLIENT_SECRET OAuth setup."
                ),
            },
            {
                "key": "whatsapp",
                "name": "WhatsApp Message Capture",
                "connected": False,
                "status": "Paste / Share Workflow Only",
                "requirements": (
                    "Personal WhatsApp groups cannot be accessed automatically. "
                    "Paste forwarded messages directly in Inbox."
                ),
            },
        ],
    }


def get_admin_overview(db: Session) -> dict:
    total = db.scalar(select(func.count(Opportunity.id))) or 0
    sample_count = (
        db.scalar(
            select(func.count(Opportunity.id)).where(Opportunity.is_demo_data.is_(True))
        )
        or 0
    )
    live_count = (
        db.scalar(
            select(func.count(Opportunity.id)).where(
                Opportunity.is_demo_data.is_(False),
                Opportunity.verification_status == "verified",
            )
        )
        or 0
    )
    pending_count = (
        db.scalar(
            select(func.count(Opportunity.id)).where(
                Opportunity.verification_status.in_(["pending_review", "unverified"])
            )
        )
        or 0
    )
    expired_count = (
        db.scalar(
            select(func.count(Opportunity.id)).where(
                Opportunity.verification_status == "expired"
            )
        )
        or 0
    )
    open_reports = (
        db.scalar(
            select(func.count(OpportunityReport.id)).where(
                OpportunityReport.status == "open"
            )
        )
        or 0
    )
    sync_runs = db.scalar(select(func.count(SourceSyncRun.id))) or 0

    return {
        "counts": {
            "total_opportunities": total,
            "sample_listings": sample_count,
            "verified_live_listings": live_count,
            "pending_review": pending_count,
            "expired_listings": expired_count,
            "open_reports": open_reports,
            "sync_runs": sync_runs,
        },
        "runtime": get_integrations_status(),
    }


def get_admin_review_queue(db: Session) -> dict:
    candidates = db.scalars(
        select(Opportunity)
        .where(Opportunity.merged_into_id.is_(None))
        .order_by(Opportunity.created_at.desc())
        .limit(60)
    ).all()

    reports = db.scalars(
        select(OpportunityReport)
        .order_by(OpportunityReport.created_at.desc())
        .limit(40)
    ).all()

    opp_map = {o.id: o.title for o in candidates}
    for r in reports:
        if r.opportunity_id not in opp_map:
            o = db.get(Opportunity, r.opportunity_id)
            if o:
                opp_map[o.id] = o.title

    return {
        "listings": [
            {
                "id": str(o.id),
                "title": o.title,
                "summary": o.summary,
                "organiser": o.organiser,
                "category": o.category,
                "mode": o.mode,
                "source_platform": o.source_platform,
                "is_demo_data": o.is_demo_data,
                "verification_status": o.verification_status,
                "official_source_url": o.official_source_url,
                "created_at": o.created_at.isoformat(),
            }
            for o in candidates
        ],
        "reports": [
            {
                "id": str(r.id),
                "opportunity_id": str(r.opportunity_id),
                "opportunity_title": opp_map.get(r.opportunity_id, "Listing"),
                "reason": r.reason,
                "details": r.details,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ],
    }


def process_admin_review(
    db: Session,
    admin_user: User,
    opp_id: UUID,
    payload: AdminReviewActionRequest,
) -> dict[str, str]:
    opp = db.get(Opportunity, opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    if payload.title:
        opp.title = payload.title.strip()
    if payload.summary:
        opp.summary = payload.summary.strip()
    if payload.review_notes:
        opp.review_notes = payload.review_notes.strip()

    if payload.action == "approve":
        opp.verification_status = "verified"
    elif payload.action == "reject":
        opp.verification_status = "rejected"
    elif payload.action == "expire":
        opp.verification_status = "expired"
    elif payload.action == "merge":
        if not payload.merge_target_id or payload.merge_target_id == opp_id:
            raise HTTPException(status_code=422, detail="Provide a valid merge_target_id")
        target = db.get(Opportunity, payload.merge_target_id)
        if not target:
            raise HTTPException(status_code=404, detail="Merge target opportunity not found")
        opp.merged_into_id = target.id
        opp.verification_status = "rejected"

    opp.last_checked_at = datetime.now(UTC)

    open_reports = db.scalars(
        select(OpportunityReport).where(
            OpportunityReport.opportunity_id == opp.id,
            OpportunityReport.status == "open",
        )
    ).all()
    for rep in open_reports:
        rep.status = "resolved"

    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            event_type=f"admin.review.{payload.action}",
            entity_type="opportunity",
            entity_id=str(opp.id),
            details={"status": opp.verification_status},
        )
    )
    db.commit()
    return {"id": str(opp.id), "verification_status": opp.verification_status}

from collections import Counter
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    Application,
    InboxItem,
    Notification,
    Opportunity,
    SavedOpportunity,
    StudentProfile,
    Task,
    User,
    UserPreference,
)
from app.schemas.productivity import NotificationResponse
from app.services.opportunity_service import list_opportunities


def list_notifications(
    db: Session, user: User, unread_only: bool = False
) -> list[NotificationResponse]:
    stmt = (
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
    )
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    rows = db.scalars(stmt.limit(50)).all()
    return [NotificationResponse.model_validate(r) for r in rows]


def mark_notification_read(
    db: Session, user: User, notif_id: UUID
) -> NotificationResponse:
    row = db.scalar(
        select(Notification).where(
            Notification.id == notif_id, Notification.user_id == user.id
        )
    )
    if not row:
        raise HTTPException(status_code=404, detail="Notification not found")
    row.is_read = True
    db.commit()
    db.refresh(row)
    return NotificationResponse.model_validate(row)


def mark_all_notifications_read(db: Session, user: User) -> dict[str, int]:
    rows = db.scalars(
        select(Notification).where(
            Notification.user_id == user.id, Notification.is_read.is_(False)
        )
    ).all()
    for r in rows:
        r.is_read = True
    db.commit()
    return {"marked_read": len(rows)}


def generate_deadline_reminders(db: Session, user: User) -> int:
    """Create non-duplicate in-app deadline reminders respecting quiet hours."""
    prefs = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if prefs and "deadline" not in (prefs.notification_categories or []):
        return 0

    now = datetime.now(UTC)
    horizon = now + timedelta(days=5)
    saved_opps = db.scalars(
        select(Opportunity)
        .join(SavedOpportunity, SavedOpportunity.opportunity_id == Opportunity.id)
        .where(
            SavedOpportunity.user_id == user.id,
            Opportunity.application_deadline_at.is_not(None),
            Opportunity.application_deadline_at >= now,
            Opportunity.application_deadline_at <= horizon,
        )
    ).all()

    created = 0
    for opp in saved_opps:
        dedup_key = f"deadline-{opp.id}-{opp.application_deadline_at.date().isoformat()}"
        exists = db.scalar(
            select(Notification).where(
                Notification.user_id == user.id, Notification.dedup_key == dedup_key
            )
        )
        if not exists:
            db.add(
                Notification(
                    user_id=user.id,
                    category="deadline",
                    title=f"Closing soon: {opp.title}",
                    body=(
                        f"Saved opportunity closes on "
                        f"{opp.application_deadline_at.strftime('%d %b %Y')}."
                    ),
                    link_url=f"/opportunities/{opp.id}",
                    dedup_key=dedup_key,
                    is_read=False,
                    delivered_channels=["in_app"],
                )
            )
            created += 1
    if created:
        db.commit()
    return created


def get_dashboard_summary(db: Session, user: User) -> dict:
    settings = get_settings()
    now = datetime.now(UTC)
    generate_deadline_reminders(db, user)

    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    top_matches = list_opportunities(
        db, user=user, sort="relevance", page=1, page_size=4
    ).items
    closing_soon = list_opportunities(
        db,
        user=user,
        deadline_window="closing_soon",
        sort="nearest_deadline",
        page=1,
        page_size=4,
    ).items
    recent_opps = list_opportunities(
        db, user=user, sort="recently_added", page=1, page_size=4
    ).items

    saved_count = len(
        db.scalars(
            select(SavedOpportunity.id).where(SavedOpportunity.user_id == user.id)
        ).all()
    )
    apps = db.scalars(select(Application).where(Application.user_id == user.id)).all()
    app_counts = Counter(a.status for a in apps)

    tasks = db.scalars(
        select(Task)
        .where(Task.user_id == user.id, Task.status != "done")
        .order_by(Task.due_at.asc())
        .limit(5)
    ).all()

    inbox_recent = db.scalars(
        select(InboxItem)
        .where(InboxItem.user_id == user.id, InboxItem.status != "archived")
        .order_by(InboxItem.created_at.desc())
        .limit(4)
    ).all()

    all_active_opps = db.scalars(
        select(Opportunity).where(
            Opportunity.merged_into_id.is_(None),
            Opportunity.verification_status.notin_(["rejected", "pending_review"]),
        )
    ).all()
    cat_counts = Counter(o.category for o in all_active_opps)
    category_chart = [
        {"category": k.replace("_", " ").title(), "count": v}
        for k, v in sorted(cat_counts.items(), key=lambda x: -x[1])
    ]
    pipeline_chart = [
        {"status": st.title(), "count": app_counts.get(st, 0)}
        for st in ["discovered", "interested", "preparing", "applying", "submitted", "selected"]
    ]

    next_actions: list[str] = []
    if profile and not profile.onboarding_completed:
        next_actions.append("Complete onboarding profile so eligibility checks stay accurate.")
    if closing_soon:
        top_closing = closing_soon[0]
        next_actions.append(
            f"Review closing-soon listing: {top_closing.title} ({top_closing.urgency_label})."
        )
    if tasks:
        next_actions.append(f"Finish next pending task: {tasks[0].title}.")
    if inbox_recent:
        next_actions.append(f"Review captured inbox item: {inbox_recent[0].title}.")
    if not next_actions:
        next_actions.append("Browse Opportunity Radar to bookmark upcoming hackathons.")

    return {
        "welcome": {
            "full_name": user.full_name,
            "branch": profile.branch if profile else None,
            "academic_year": profile.academic_year if profile else None,
            "city": profile.city if profile else None,
            "generated_at": now.isoformat(),
        },
        "counts": {
            "saved": saved_count,
            "applications": len(apps),
            "pending_tasks": len(tasks),
            "unread_inbox": sum(1 for i in inbox_recent if i.status == "unread"),
        },
        "top_matches": [m.model_dump() for m in top_matches],
        "closing_soon": [c.model_dump() for c in closing_soon],
        "recently_added": [r.model_dump() for r in recent_opps],
        "upcoming_tasks": [
            {
                "id": str(t.id),
                "title": t.title,
                "priority": t.priority,
                "status": t.status,
                "due_at": t.due_at.isoformat() if t.due_at else None,
            }
            for t in tasks
        ],
        "recent_inbox": [
            {
                "id": str(i.id),
                "title": i.title,
                "status": i.status,
                "source_type": i.source_type,
            }
            for i in inbox_recent
        ],
        "suggested_next_actions": next_actions,
        "charts": {
            "opportunities_by_category": category_chart,
            "application_pipeline": pipeline_chart,
            "is_sample_included": any(o.is_demo_data for o in all_active_opps),
        },
        "email_notifications_configured": settings.is_email_configured,
    }

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Task, User
from app.services.opportunity_service import get_opportunity_detail, list_opportunities
from app.services.profile_service import get_profile_bundle


def tool_search_opportunities(
    db: Session,
    user: User,
    *,
    query: str | None = None,
    category: str | None = None,
    mode: str | None = None,
) -> dict[str, Any]:
    res = list_opportunities(
        db,
        user=user,
        q=query,
        category=category,
        mode=mode,
        sort="relevance",
        page=1,
        page_size=5,
    )
    return {
        "total": res.total,
        "items": [
            {
                "id": str(i.id),
                "title": i.title,
                "category": i.category,
                "mode": i.mode,
                "eligibility_status": i.eligibility_status,
                "relevance_score": i.relevance_score,
                "urgency_label": i.urgency_label,
                "is_demo_data": i.is_demo_data,
                "source_platform": i.source_platform,
                "match_reasons": i.match_reasons[:2],
            }
            for i in res.items
        ],
    }


def tool_get_opportunity_details(db: Session, user: User, opp_id: str) -> dict[str, Any]:
    detail = get_opportunity_detail(db, UUID(opp_id), user)
    return {
        "id": str(detail.id),
        "title": detail.title,
        "organiser": detail.organiser,
        "mode": detail.mode,
        "is_demo_data": detail.is_demo_data,
        "source_platform": detail.source_platform,
        "eligibility_status": detail.eligibility_status,
        "passed_reasons": detail.eligibility_report.passed_reasons,
        "failed_reasons": detail.eligibility_report.failed_reasons,
        "unknown_reasons": detail.eligibility_report.unknown_reasons,
    }


def tool_check_eligibility(db: Session, user: User, opp_id: str) -> dict[str, Any]:
    detail = get_opportunity_detail(db, UUID(opp_id), user)
    return detail.eligibility_report.model_dump(mode="json")


def tool_get_student_profile(db: Session, user: User) -> dict[str, Any]:
    bundle = get_profile_bundle(db, user)
    return {
        "full_name": bundle.full_name,
        "branch": bundle.profile.branch,
        "degree": bundle.profile.degree,
        "academic_year": bundle.profile.academic_year,
        "city": bundle.profile.city,
        "state": bundle.profile.state,
        "country": bundle.profile.country,
        "skills": [f"{s.name} ({s.proficiency})" for s in bundle.skills],
        "interests": bundle.profile.interests,
        "missing_for_eligibility": [m.field for m in bundle.missing_for_eligibility],
    }


def tool_get_upcoming_deadlines(db: Session, user: User) -> dict[str, Any]:
    now = datetime.now(UTC)
    horizon = now + timedelta(days=14)
    opps = list_opportunities(
        db, user=user, deadline_window="this_month", sort="nearest_deadline", page=1, page_size=5
    ).items
    tasks = db.scalars(
        select(Task)
        .where(
            Task.user_id == user.id,
            Task.status != "done",
            Task.due_at.is_not(None),
            Task.due_at <= horizon,
        )
        .order_by(Task.due_at.asc())
        .limit(5)
    ).all()
    return {
        "opportunities_due": [
            {
                "id": str(o.id),
                "title": o.title,
                "urgency": o.urgency_label,
                "is_demo_data": o.is_demo_data,
            }
            for o in opps
        ],
        "tasks_due": [
            {
                "id": str(t.id),
                "title": t.title,
                "priority": t.priority,
                "due_at": t.due_at.isoformat() if t.due_at else None,
            }
            for t in tasks
        ],
    }


def tool_create_task_draft(
    *,
    title: str,
    priority: str = "medium",
    due_date_iso: str | None = None,
    opportunity_id: str | None = None,
) -> dict[str, Any]:
    return {
        "action_type": "create_task",
        "title": title[:200],
        "summary": f"Create task '{title[:120]}' with priority {priority}.",
        "payload": {
            "title": title[:200],
            "priority": priority,
            "due_at": due_date_iso,
            "opportunity_id": opportunity_id,
        },
    }


def tool_generate_preparation_plan(
    *,
    opp_id: str,
    opp_title: str,
    template_days: int = 7,
) -> dict[str, Any]:
    days = template_days if template_days in {3, 7, 30} else 7
    return {
        "action_type": "create_roadmap",
        "title": f"{days}-day prep plan for {opp_title[:120]}",
        "summary": f"Generate {days}-day preparation roadmap and starter tasks for {opp_title}.",
        "payload": {
            "opportunity_id": opp_id,
            "template_days": days,
        },
    }

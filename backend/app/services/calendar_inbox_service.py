import re
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException
from icalendar import Calendar, Event
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import validate_public_http_url
from app.models.entities import (
    AuditEvent,
    CalendarEvent,
    InboxItem,
    Opportunity,
    OpportunityRequirement,
    OpportunitySource,
    StudentProfile,
    Task,
    User,
)
from app.schemas.productivity import (
    CalendarEventCreate,
    CalendarEventResponse,
    InboxConvertRequest,
    InboxItemCreate,
    InboxItemResponse,
    InboxItemUpdate,
    WeeklyPlanResponse,
    WeeklyPlanSuggestion,
)


def _aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def list_calendar_events(db: Session, user: User) -> list[CalendarEventResponse]:
    rows = db.scalars(
        select(CalendarEvent)
        .where(CalendarEvent.user_id == user.id)
        .order_by(CalendarEvent.start_at.asc())
    ).all()
    return [CalendarEventResponse.model_validate(r) for r in rows]


def create_calendar_event(
    db: Session, user: User, payload: CalendarEventCreate
) -> CalendarEventResponse:
    ev = CalendarEvent(
        user_id=user.id,
        opportunity_id=payload.opportunity_id,
        task_id=payload.task_id,
        title=payload.title.strip(),
        description=payload.description,
        event_type=payload.event_type,
        start_at=payload.start_at,
        end_at=payload.end_at,
        timezone=payload.timezone or "Asia/Kolkata",
        is_date_only=payload.is_date_only,
        location=payload.location,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return CalendarEventResponse.model_validate(ev)


def delete_calendar_event(db: Session, user: User, event_id: UUID) -> dict[str, str]:
    ev = db.scalar(
        select(CalendarEvent).where(CalendarEvent.id == event_id, CalendarEvent.user_id == user.id)
    )
    if not ev:
        raise HTTPException(status_code=404, detail="Calendar event not found")
    db.delete(ev)
    db.commit()
    return {"deleted": str(event_id)}


def export_calendar_ics(db: Session, user: User) -> bytes:
    """Export user's calendar events and due tasks as a valid RFC 5545 .ics calendar."""
    cal = Calendar()
    cal.add("prodid", "-//OpportunityOS//Student Calendar//EN")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", f"OpportunityOS ({user.full_name})")

    events = db.scalars(
        select(CalendarEvent)
        .where(CalendarEvent.user_id == user.id)
        .order_by(CalendarEvent.start_at.asc())
    ).all()
    for ev in events:
        vev = Event()
        vev.add("uid", f"event-{ev.id}@opportunityos.local")
        vev.add("summary", ev.title)
        if ev.description:
            vev.add("description", ev.description)
        if ev.location:
            vev.add("location", ev.location)
        start_dt = _aware(ev.start_at)
        if ev.is_date_only:
            vev.add("dtstart", start_dt.date())
            end_d = _aware(ev.end_at).date() if ev.end_at else start_dt.date() + timedelta(days=1)
            vev.add("dtend", end_d)
        else:
            vev.add("dtstart", start_dt)
            vev.add("dtend", _aware(ev.end_at) if ev.end_at else start_dt + timedelta(hours=1))
        vev.add("dtstamp", datetime.now(UTC))
        cal.add_component(vev)

    tasks = db.scalars(
        select(Task)
        .where(Task.user_id == user.id, Task.due_at.is_not(None), Task.status != "done")
        .order_by(Task.due_at.asc())
    ).all()
    for t in tasks:
        if not t.due_at:
            continue
        vev = Event()
        vev.add("uid", f"task-{t.id}@opportunityos.local")
        vev.add("summary", f"[Task] {t.title}")
        if t.description:
            vev.add("description", t.description)
        due = _aware(t.due_at)
        if t.is_date_only:
            vev.add("dtstart", due.date())
        else:
            vev.add("dtstart", due)
            vev.add("dtend", due + timedelta(minutes=t.estimated_minutes or 45))
        vev.add("dtstamp", datetime.now(UTC))
        cal.add_component(vev)

    return cal.to_ical()


def generate_weekly_plan(db: Session, user: User) -> WeeklyPlanResponse:
    """Recommend a study/prep block plan from deadlines & user availability (read-only)."""
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    avail_hours = (profile.weekly_availability_hours if profile else None) or 10
    budget_minutes = avail_hours * 60

    tasks = db.scalars(
        select(Task)
        .where(Task.user_id == user.id, Task.status != "done")
        .order_by(Task.due_at.asc())
    ).all()

    prio_rank = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
    tasks_sorted = sorted(
        tasks,
        key=lambda t: (
            t.due_at is None,
            _aware(t.due_at) if t.due_at else datetime(2099, 1, 1, tzinfo=UTC),
            prio_rank.get(t.priority, 2),
        ),
    )

    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    suggestions: list[WeeklyPlanSuggestion] = []
    used = 0
    for idx, t in enumerate(tasks_sorted[:7]):
        est = min(180, t.estimated_minutes or 60)
        if used + est > budget_minutes and suggestions:
            break
        used += est
        reason = (
            f"Due {t.due_at.strftime('%d %b')}"
            if t.due_at
            else f"Priority: {t.priority}"
        )
        suggestions.append(
            WeeklyPlanSuggestion(
                day_label=days[idx % len(days)],
                task_id=t.id,
                title=t.title,
                estimated_minutes=est,
                reason=reason,
            )
        )

    return WeeklyPlanResponse(
        weekly_availability_hours=avail_hours,
        total_planned_minutes=used,
        note=(
            "Suggested weekly focus plan based on your pending tasks and "
            f"{avail_hours}h/week profile availability. External calendars are not modified."
        ),
        suggestions=suggestions,
    )


def _extract_deterministic_capture(title: str, raw_content: str, source_url: str | None) -> dict:
    text = f"{title}\n{raw_content}"
    lower = text.lower()
    urls = re.findall(r"https?://[^\s<>'\"]+", raw_content)
    detected_url = source_url or (urls[0] if urls else None)

    category = "other"
    if "hackathon" in lower or "buildathon" in lower:
        category = "hackathon"
    elif "intern" in lower:
        category = "internship"
    elif "workshop" in lower or "bootcamp" in lower or "seminar" in lower:
        category = "workshop"
    elif "scholarship" in lower or "grant" in lower:
        category = "scholarship"
    elif "fellowship" in lower:
        category = "fellowship"
    elif "research" in lower:
        category = "research"

    mode = "online"
    if "in-person" in lower or "seminar hall" in lower or "campus" in lower or "offline" in lower:
        mode = "in_person"
    elif "hybrid" in lower:
        mode = "hybrid"

    deadline_matches = re.findall(
        r"\b(20\d{2}-\d{2}-\d{2}|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*20?\d{0,2})\b",
        lower,
    )
    return {
        "suggested_title": title.strip(),
        "category": category,
        "mode": mode,
        "detected_url": detected_url,
        "deadline_hint": deadline_matches[0] if deadline_matches else None,
        "extraction_mode": "deterministic",
    }


def list_inbox_items(db: Session, user: User, status: str | None = None) -> list[InboxItemResponse]:
    stmt = (
        select(InboxItem)
        .where(InboxItem.user_id == user.id)
        .order_by(InboxItem.created_at.desc())
    )
    if status and status != "all":
        stmt = stmt.where(InboxItem.status == status)
    rows = db.scalars(stmt).all()
    return [InboxItemResponse.model_validate(r) for r in rows]


def create_inbox_item(db: Session, user: User, payload: InboxItemCreate) -> InboxItemResponse:
    cleaned_url = None
    if payload.source_url:
        ok, res = validate_public_http_url(payload.source_url)
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid capture URL: {res}")
        cleaned_url = res

    extracted = _extract_deterministic_capture(payload.title, payload.raw_content, cleaned_url)
    item = InboxItem(
        user_id=user.id,
        title=payload.title.strip(),
        source_type=payload.source_type,
        source_label=payload.source_label,
        source_url=cleaned_url,
        raw_content=payload.raw_content.strip(),
        extracted_payload=extracted,
        status="unread",
        captured_at=payload.captured_at or datetime.now(UTC),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return InboxItemResponse.model_validate(item)


def update_inbox_item(
    db: Session, user: User, item_id: UUID, payload: InboxItemUpdate
) -> InboxItemResponse:
    item = db.scalar(
        select(InboxItem).where(InboxItem.id == item_id, InboxItem.user_id == user.id)
    )
    if not item:
        raise HTTPException(status_code=404, detail="Inbox item not found")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return InboxItemResponse.model_validate(item)


def delete_inbox_item(db: Session, user: User, item_id: UUID) -> dict[str, str]:
    item = db.scalar(
        select(InboxItem).where(InboxItem.id == item_id, InboxItem.user_id == user.id)
    )
    if not item:
        raise HTTPException(status_code=404, detail="Inbox item not found")
    db.delete(item)
    db.commit()
    return {"deleted": str(item_id)}


def convert_inbox_item(
    db: Session, user: User, item_id: UUID, payload: InboxConvertRequest
) -> dict[str, str]:
    item = db.scalar(
        select(InboxItem).where(InboxItem.id == item_id, InboxItem.user_id == user.id)
    )
    if not item:
        raise HTTPException(status_code=404, detail="Inbox item not found")

    if payload.target_type == "task":
        task = Task(
            user_id=user.id,
            title=payload.title.strip(),
            description=payload.summary or item.raw_content[:1500],
            category=payload.category or "general",
            priority="medium",
            status="todo",
            due_at=payload.due_at,
        )
        db.add(task)
        db.flush()
        item.status = "converted"
        item.converted_type = "task"
        item.converted_entity_id = task.id
        db.commit()
        return {"converted_type": "task", "entity_id": str(task.id)}

    # Convert to opportunity submission (pending_review for students)
    src_url = payload.official_source_url or item.source_url
    if src_url:
        ok, res = validate_public_http_url(src_url)
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid URL: {res}")
        src_url = res

    manual_src = db.scalar(select(OpportunitySource).where(OpportunitySource.key == "manual"))
    opp = Opportunity(
        title=payload.title.strip(),
        slug=f"inbox-{str(item.id)[:8]}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}",
        summary=(payload.summary or item.raw_content[:260]).strip(),
        description=item.raw_content,
        category=payload.category or "hackathon",
        organiser=(payload.organiser or item.source_label or "Community Capture").strip(),
        mode=payload.mode,
        application_deadline_at=payload.due_at,
        official_source_url=src_url,
        registration_url=src_url,
        source_platform="Manual Submission",
        source_id=manual_src.id if manual_src else None,
        is_demo_data=False,
        verification_status="verified" if user.role == "admin" else "pending_review",
        submitted_by_user_id=user.id,
        last_checked_at=datetime.now(UTC),
    )
    db.add(opp)
    db.flush()
    db.add(
        OpportunityRequirement(
            opportunity_id=opp.id,
            open_to_all_countries=None,
            source_eligibility_text=f"Converted from inbox capture ({item.source_type}).",
        )
    )
    db.add(
        AuditEvent(
            actor_user_id=user.id,
            event_type="inbox.converted_to_opportunity",
            entity_type="opportunity",
            entity_id=str(opp.id),
            details={"inbox_item_id": str(item.id)},
        )
    )
    item.status = "converted"
    item.converted_type = "opportunity_submission"
    item.converted_entity_id = opp.id
    db.commit()
    return {"converted_type": "opportunity_submission", "entity_id": str(opp.id)}

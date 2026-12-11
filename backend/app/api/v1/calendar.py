from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.productivity import (
    CalendarEventCreate,
    CalendarEventResponse,
    WeeklyPlanResponse,
)
from app.services.calendar_inbox_service import (
    create_calendar_event,
    delete_calendar_event,
    export_calendar_ics,
    generate_weekly_plan,
    list_calendar_events,
)

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("/events", response_model=list[CalendarEventResponse])
def get_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_calendar_events(db, current_user)


@router.post("/events", response_model=CalendarEventResponse, status_code=201)
def post_event(
    payload: CalendarEventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_calendar_event(db, current_user, payload)


@router.delete("/events/{event_id}")
def remove_event(
    event_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return delete_calendar_event(db, current_user, event_id)


@router.get("/weekly-plan", response_model=WeeklyPlanResponse)
def get_weekly_plan(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return generate_weekly_plan(db, current_user)


@router.get("/export.ics")
def download_ics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ics_bytes = export_calendar_ics(db, current_user)
    return Response(
        content=ics_bytes,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="opportunityos.ics"'},
    )

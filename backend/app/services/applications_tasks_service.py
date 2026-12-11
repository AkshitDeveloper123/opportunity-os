from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import validate_public_http_url
from app.models.entities import (
    Application,
    Opportunity,
    Task,
    TaskSubtask,
    Team,
    User,
)
from app.schemas.common import APPLICATION_STATUSES
from app.schemas.productivity import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationUpdate,
    SubtaskInput,
    SubtaskResponse,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
)


def _app_to_response(db: Session, app_row: Application) -> ApplicationResponse:
    linked_count = (
        db.scalar(
            select(func.count(Task.id)).where(Task.application_id == app_row.id)
        )
        or 0
    )
    opp = app_row.opportunity
    return ApplicationResponse(
        id=app_row.id,
        user_id=app_row.user_id,
        opportunity_id=app_row.opportunity_id,
        opportunity_title=opp.title if opp else app_row.title_override,
        opportunity_deadline=opp.application_deadline_at if opp else None,
        opportunity_is_demo=opp.is_demo_data if opp else False,
        title_override=app_row.title_override,
        status=app_row.status,
        notes=app_row.notes,
        next_action=app_row.next_action,
        next_action_due_at=app_row.next_action_due_at,
        external_link=app_row.external_link,
        applied_at=app_row.applied_at,
        linked_task_count=linked_count,
        created_at=app_row.created_at,
        updated_at=app_row.updated_at,
    )


def list_applications(
    db: Session, user: User, status: str | None = None
) -> list[ApplicationResponse]:
    stmt = (
        select(Application)
        .options(selectinload(Application.opportunity))
        .where(Application.user_id == user.id)
        .order_by(Application.updated_at.desc())
    )
    if status and status != "all":
        stmt = stmt.where(Application.status == status)
    rows = db.scalars(stmt).all()
    return [_app_to_response(db, row) for row in rows]


def create_application(
    db: Session, user: User, payload: ApplicationCreate
) -> ApplicationResponse:
    if payload.status not in APPLICATION_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid application status")

    opp = None
    if payload.opportunity_id:
        opp = db.get(Opportunity, payload.opportunity_id)
        if not opp:
            raise HTTPException(status_code=404, detail="Opportunity not found")
        existing = db.scalar(
            select(Application).where(
                Application.user_id == user.id,
                Application.opportunity_id == opp.id,
            )
        )
        if existing:
            return _app_to_response(db, existing)
    elif not payload.title_override:
        raise HTTPException(
            status_code=422, detail="Provide opportunity_id or title_override"
        )

    if payload.external_link:
        ok, msg = validate_public_http_url(payload.external_link)
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid link: {msg}")

    row = Application(
        user_id=user.id,
        opportunity_id=payload.opportunity_id,
        title_override=payload.title_override,
        status=payload.status,
        notes=payload.notes,
        next_action=payload.next_action,
        next_action_due_at=payload.next_action_due_at,
        external_link=payload.external_link or (opp.registration_url if opp else None),
        applied_at=datetime.now(UTC) if payload.status == "submitted" else None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _app_to_response(db, row)


def update_application(
    db: Session, user: User, app_id: UUID, payload: ApplicationUpdate
) -> ApplicationResponse:
    row = db.scalar(
        select(Application)
        .options(selectinload(Application.opportunity))
        .where(Application.id == app_id, Application.user_id == user.id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")

    data = payload.model_dump(exclude_unset=True)
    if "status" in data and data["status"] is not None:
        if data["status"] not in APPLICATION_STATUSES:
            raise HTTPException(status_code=422, detail="Invalid application status")
        if data["status"] == "submitted" and row.applied_at is None:
            row.applied_at = datetime.now(UTC)

    if "external_link" in data and data["external_link"]:
        ok, msg = validate_public_http_url(data["external_link"])
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid link: {msg}")

    for k, v in data.items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return _app_to_response(db, row)


def delete_application(db: Session, user: User, app_id: UUID) -> dict[str, str]:
    row = db.scalar(
        select(Application).where(Application.id == app_id, Application.user_id == user.id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Application not found")
    db.delete(row)
    db.commit()
    return {"deleted": str(app_id)}


def _task_to_response(task: Task) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        user_id=task.user_id,
        opportunity_id=task.opportunity_id,
        application_id=task.application_id,
        team_id=task.team_id,
        title=task.title,
        description=task.description,
        category=task.category,
        priority=task.priority,
        status=task.status,
        due_at=task.due_at,
        is_date_only=task.is_date_only,
        estimated_minutes=task.estimated_minutes,
        completed_at=task.completed_at,
        subtasks=[SubtaskResponse.model_validate(s) for s in (task.subtasks or [])],
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def list_tasks(
    db: Session,
    user: User,
    *,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    team_id: UUID | None = None,
    sort: str = "due_at",
) -> list[TaskResponse]:
    stmt = (
        select(Task)
        .options(selectinload(Task.subtasks))
        .where(Task.user_id == user.id)
    )
    if status and status != "all":
        stmt = stmt.where(Task.status == status)
    if priority and priority != "all":
        stmt = stmt.where(Task.priority == priority)
    if category and category != "all":
        stmt = stmt.where(Task.category == category)
    if team_id:
        stmt = stmt.where(Task.team_id == team_id)

    rows = list(db.scalars(stmt.order_by(Task.created_at.desc())).all())
    prio_rank = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
    far_future = datetime(2099, 1, 1, tzinfo=UTC)

    def _aware(dt: datetime | None) -> datetime:
        if dt is None:
            return far_future
        return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)

    if sort == "priority":
        rows.sort(
            key=lambda t: (t.status == "done", prio_rank.get(t.priority, 2), _aware(t.due_at))
        )
    else:
        rows.sort(
            key=lambda t: (t.status == "done", _aware(t.due_at), prio_rank.get(t.priority, 2))
        )
    return [_task_to_response(t) for t in rows]


def create_task(db: Session, user: User, payload: TaskCreate) -> TaskResponse:
    if payload.application_id:
        app_row = db.scalar(
            select(Application).where(
                Application.id == payload.application_id, Application.user_id == user.id
            )
        )
        if not app_row:
            raise HTTPException(status_code=404, detail="Linked application not found")

    if payload.team_id:
        team_row = db.scalar(
            select(Team).where(Team.id == payload.team_id, Team.owner_user_id == user.id)
        )
        if not team_row:
            raise HTTPException(status_code=404, detail="Linked team not found")

    task = Task(
        user_id=user.id,
        opportunity_id=payload.opportunity_id,
        application_id=payload.application_id,
        team_id=payload.team_id,
        title=payload.title.strip(),
        description=payload.description,
        category=payload.category,
        priority=payload.priority,
        status=payload.status,
        due_at=payload.due_at,
        is_date_only=payload.is_date_only,
        estimated_minutes=payload.estimated_minutes,
        completed_at=datetime.now(UTC) if payload.status == "done" else None,
    )
    db.add(task)
    db.flush()

    for idx, sub in enumerate(payload.subtasks):
        db.add(
            TaskSubtask(
                task_id=task.id,
                title=sub.title.strip(),
                is_completed=sub.is_completed,
                position=idx,
            )
        )
    db.commit()
    db.refresh(task)
    return _task_to_response(task)


def update_task(db: Session, user: User, task_id: UUID, payload: TaskUpdate) -> TaskResponse:
    task = db.scalar(
        select(Task)
        .options(selectinload(Task.subtasks))
        .where(Task.id == task_id, Task.user_id == user.id)
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    data = payload.model_dump(exclude_unset=True)
    if "status" in data and data["status"] is not None:
        if data["status"] == "done" and task.completed_at is None:
            task.completed_at = datetime.now(UTC)
        elif data["status"] != "done":
            task.completed_at = None

    for k, v in data.items():
        setattr(task, k, v)
    db.commit()
    db.refresh(task)
    return _task_to_response(task)


def delete_task(db: Session, user: User, task_id: UUID) -> dict[str, str]:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user.id))
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"deleted": str(task_id)}


def add_subtask(db: Session, user: User, task_id: UUID, payload: SubtaskInput) -> TaskResponse:
    task = db.scalar(
        select(Task)
        .options(selectinload(Task.subtasks))
        .where(Task.id == task_id, Task.user_id == user.id)
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    pos = len(task.subtasks or [])
    db.add(
        TaskSubtask(
            task_id=task.id,
            title=payload.title.strip(),
            is_completed=payload.is_completed,
            position=pos,
        )
    )
    db.commit()
    db.refresh(task)
    return _task_to_response(task)


def toggle_subtask(
    db: Session, user: User, task_id: UUID, subtask_id: UUID
) -> TaskResponse:
    task = db.scalar(
        select(Task)
        .options(selectinload(Task.subtasks))
        .where(Task.id == task_id, Task.user_id == user.id)
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    sub = next((s for s in task.subtasks if s.id == subtask_id), None)
    if not sub:
        raise HTTPException(status_code=404, detail="Subtask not found")
    sub.is_completed = not sub.is_completed
    db.commit()
    db.refresh(task)
    return _task_to_response(task)

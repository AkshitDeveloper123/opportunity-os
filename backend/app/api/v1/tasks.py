from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.productivity import (
    SubtaskInput,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
)
from app.services.applications_tasks_service import (
    add_subtask,
    create_task,
    delete_task,
    list_tasks,
    toggle_subtask,
    update_task,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskResponse])
def get_tasks(
    status: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    category: str | None = Query(default=None),
    team_id: UUID | None = Query(default=None),
    sort: str = Query(default="due_at"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_tasks(
        db,
        current_user,
        status=status,
        priority=priority,
        category=category,
        team_id=team_id,
        sort=sort,
    )


@router.post("", response_model=TaskResponse, status_code=201)
def post_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_task(db, current_user, payload)


@router.patch("/{task_id}", response_model=TaskResponse)
def patch_task(
    task_id: UUID,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_task(db, current_user, task_id, payload)


@router.delete("/{task_id}")
def remove_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return delete_task(db, current_user, task_id)


@router.post("/{task_id}/subtasks", response_model=TaskResponse, status_code=201)
def post_subtask(
    task_id: UUID,
    payload: SubtaskInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return add_subtask(db, current_user, task_id, payload)


@router.post("/{task_id}/subtasks/{subtask_id}/toggle", response_model=TaskResponse)
def toggle_task_subtask(
    task_id: UUID,
    subtask_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return toggle_subtask(db, current_user, task_id, subtask_id)

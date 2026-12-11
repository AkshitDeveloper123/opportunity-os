from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.productivity import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationUpdate,
)
from app.services.applications_tasks_service import (
    create_application,
    delete_application,
    list_applications,
    update_application,
)

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=list[ApplicationResponse])
def get_applications(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_applications(db, current_user, status=status)


@router.post("", response_model=ApplicationResponse, status_code=201)
def post_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_application(db, current_user, payload)


@router.patch("/{app_id}", response_model=ApplicationResponse)
def patch_application(
    app_id: UUID,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_application(db, current_user, app_id, payload)


@router.delete("/{app_id}")
def remove_application(
    app_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return delete_application(db, current_user, app_id)

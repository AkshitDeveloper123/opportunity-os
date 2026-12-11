from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.database import get_db
from app.models.entities import User
from app.schemas.productivity import AdminReviewActionRequest
from app.services.admin_service import (
    get_admin_overview,
    get_admin_review_queue,
    get_integrations_status,
    process_admin_review,
)

router = APIRouter(tags=["admin_and_settings"])


@router.get("/settings/integrations")
def read_integrations_status(_user: User = Depends(get_current_user)):
    return get_integrations_status()


@router.get("/admin/overview")
def read_admin_overview(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return get_admin_overview(db)


@router.get("/admin/review")
def read_admin_review_queue(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return get_admin_review_queue(db)


@router.post("/admin/review/{opp_id}")
def act_on_review_item(
    opp_id: UUID,
    payload: AdminReviewActionRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    return process_admin_review(db, admin_user, opp_id, payload)

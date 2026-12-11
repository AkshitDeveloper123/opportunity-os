from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.productivity import (
    InboxConvertRequest,
    InboxItemCreate,
    InboxItemResponse,
    InboxItemUpdate,
)
from app.services.calendar_inbox_service import (
    convert_inbox_item,
    create_inbox_item,
    delete_inbox_item,
    list_inbox_items,
    update_inbox_item,
)

router = APIRouter(prefix="/inbox", tags=["inbox"])


@router.get("/items", response_model=list[InboxItemResponse])
def get_inbox(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_inbox_items(db, current_user, status=status)


@router.post("/items", response_model=InboxItemResponse, status_code=201)
def post_inbox_item(
    payload: InboxItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_inbox_item(db, current_user, payload)


@router.patch("/items/{item_id}", response_model=InboxItemResponse)
def patch_inbox_item(
    item_id: UUID,
    payload: InboxItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_inbox_item(db, current_user, item_id, payload)


@router.delete("/items/{item_id}")
def remove_inbox_item(
    item_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return delete_inbox_item(db, current_user, item_id)


@router.post("/items/{item_id}/convert")
def convert_item(
    item_id: UUID,
    payload: InboxConvertRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return convert_inbox_item(db, current_user, item_id, payload)

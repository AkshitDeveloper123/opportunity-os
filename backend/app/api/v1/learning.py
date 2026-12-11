from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.productivity import (
    LearningResourceInput,
    LearningResourceUpdate,
    LearningRoadmapCreate,
    LearningRoadmapResponse,
    LearningRoadmapUpdate,
)
from app.services.learning_teams_service import (
    add_learning_resource,
    create_roadmap,
    export_roadmap_markdown,
    list_roadmaps,
    update_learning_resource,
    update_roadmap,
)

router = APIRouter(prefix="/learning", tags=["learning"])


@router.get("/roadmaps", response_model=list[LearningRoadmapResponse])
def get_roadmaps(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_roadmaps(db, current_user)


@router.post("/roadmaps", response_model=LearningRoadmapResponse, status_code=201)
def post_roadmap(
    payload: LearningRoadmapCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_roadmap(db, current_user, payload)


@router.patch("/roadmaps/{roadmap_id}", response_model=LearningRoadmapResponse)
def patch_roadmap(
    roadmap_id: UUID,
    payload: LearningRoadmapUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_roadmap(db, current_user, roadmap_id, payload)


@router.post(
    "/roadmaps/{roadmap_id}/resources",
    response_model=LearningRoadmapResponse,
    status_code=201,
)
def post_resource(
    roadmap_id: UUID,
    payload: LearningResourceInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return add_learning_resource(db, current_user, roadmap_id, payload)


@router.patch(
    "/roadmaps/{roadmap_id}/resources/{resource_id}",
    response_model=LearningRoadmapResponse,
)
def patch_resource(
    roadmap_id: UUID,
    resource_id: UUID,
    payload: LearningResourceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_learning_resource(db, current_user, roadmap_id, resource_id, payload)


@router.get("/roadmaps/{roadmap_id}/export-markdown")
def get_roadmap_markdown(
    roadmap_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return export_roadmap_markdown(db, current_user, roadmap_id)

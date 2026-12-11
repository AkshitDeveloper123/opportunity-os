from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.productivity import (
    AchievementCreate,
    AchievementResponse,
    TeamCreate,
    TeamMemberAdd,
    TeamResponse,
)
from app.services.learning_teams_service import (
    add_team_member,
    create_achievement,
    create_team,
    delete_achievement,
    export_profile_summary,
    list_achievements,
    list_local_teammate_candidates,
    list_teams,
)

router = APIRouter(tags=["teams_and_achievements"])


@router.get("/teams", response_model=list[TeamResponse])
def get_teams(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_teams(db, current_user)


@router.post("/teams", response_model=TeamResponse, status_code=201)
def post_team(
    payload: TeamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_team(db, current_user, payload)


@router.post("/teams/{team_id}/members", response_model=TeamResponse, status_code=201)
def post_team_member(
    team_id: UUID,
    payload: TeamMemberAdd,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return add_team_member(db, current_user, team_id, payload)


@router.get("/teams/candidates")
def get_teammate_candidates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_local_teammate_candidates(db, current_user)


@router.get("/achievements", response_model=list[AchievementResponse])
def get_achievements(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_achievements(db, current_user)


@router.post("/achievements", response_model=AchievementResponse, status_code=201)
def post_achievement(
    payload: AchievementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_achievement(db, current_user, payload)


@router.delete("/achievements/{ach_id}")
def remove_achievement(
    ach_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return delete_achievement(db, current_user, ach_id)


@router.get("/profiles/me/export")
def export_my_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return export_profile_summary(db, current_user)

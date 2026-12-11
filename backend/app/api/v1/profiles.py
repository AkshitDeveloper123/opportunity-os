from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import Skill, User
from app.schemas.profile import (
    ProfileBundleResponse,
    SkillResponse,
    StudentProfileUpdate,
    UserPreferenceUpdate,
    UserSkillInput,
)
from app.services.profile_service import (
    add_or_update_user_skill,
    get_profile_bundle,
    remove_user_skill,
    update_student_profile,
    update_user_preferences,
)

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("/me", response_model=ProfileBundleResponse)
def read_my_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_profile_bundle(db, current_user)


@router.patch("/me", response_model=ProfileBundleResponse)
def patch_my_profile(
    payload: StudentProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_student_profile(db, current_user, payload)


@router.put("/me/preferences", response_model=ProfileBundleResponse)
def put_my_preferences(
    payload: UserPreferenceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_user_preferences(db, current_user, payload)


@router.post("/me/skills", response_model=ProfileBundleResponse, status_code=201)
def add_my_skill(
    payload: UserSkillInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return add_or_update_user_skill(db, current_user, payload)


@router.delete("/me/skills/{user_skill_id}", response_model=ProfileBundleResponse)
def delete_my_skill(
    user_skill_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return remove_user_skill(db, current_user, user_skill_id)


@router.get("/skills/catalog", response_model=list[SkillResponse])
def list_skills_catalog(db: Session = Depends(get_db)):
    skills = db.scalars(select(Skill).order_by(Skill.name.asc())).all()
    return [SkillResponse.model_validate(s) for s in skills]

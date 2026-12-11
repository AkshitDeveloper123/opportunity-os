import re

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.entities import (
    Skill,
    StudentProfile,
    User,
    UserPreference,
    UserSkill,
)
from app.schemas.profile import (
    MissingProfileField,
    ProfileBundleResponse,
    StudentProfileResponse,
    StudentProfileUpdate,
    UserPreferenceResponse,
    UserPreferenceUpdate,
    UserSkillInput,
    UserSkillResponse,
)


def slugify_skill(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "skill"


def ensure_profile_and_prefs(db: Session, user: User) -> tuple[StudentProfile, UserPreference]:
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if not profile:
        profile = StudentProfile(user_id=user.id, country="India", interests=[])
        db.add(profile)
        db.flush()

    prefs = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if not prefs:
        prefs = UserPreference(
            user_id=user.id,
            preferred_categories=["hackathon"],
            preferred_modes=["online", "hybrid", "in_person"],
        )
        db.add(prefs)
        db.flush()

    db.commit()
    db.refresh(profile)
    db.refresh(prefs)
    return profile, prefs


def compute_missing_fields(profile: StudentProfile, skills_count: int) -> list[MissingProfileField]:
    missing: list[MissingProfileField] = []
    if not profile.country:
        missing.append(
            MissingProfileField(
                field="country",
                label="Country of residence",
                impact="Required to confirm regional and national hackathon eligibility.",
            )
        )
    if not profile.state or not profile.city:
        missing.append(
            MissingProfileField(
                field="location",
                label="State and city",
                impact="Needed to verify city/state-restricted in-person events.",
            )
        )
    if not profile.degree or not profile.branch or not profile.academic_year:
        missing.append(
            MissingProfileField(
                field="academics",
                label="Degree, branch, and academic year",
                impact="Required for student-only, branch, and year-gated opportunities.",
            )
        )
    if skills_count == 0:
        missing.append(
            MissingProfileField(
                field="skills",
                label="Technical skills",
                impact="Improves skill-gap analysis and relevance explanations.",
            )
        )
    if not profile.nationality:
        missing.append(
            MissingProfileField(
                field="nationality",
                label="Nationality (optional)",
                impact="Only used when an opportunity explicitly restricts by nationality.",
            )
        )
    if profile.age is None:
        missing.append(
            MissingProfileField(
                field="age",
                label="Age (optional)",
                impact="Only used when an opportunity enforces an explicit age bound.",
            )
        )
    return missing


def get_profile_bundle(db: Session, user: User) -> ProfileBundleResponse:
    profile, prefs = ensure_profile_and_prefs(db, user)
    user_skills = db.scalars(
        select(UserSkill)
        .options(selectinload(UserSkill.skill))
        .where(UserSkill.user_id == user.id)
        .order_by(UserSkill.created_at.asc())
    ).all()

    skills_out = [
        UserSkillResponse(
            id=us.id,
            skill_id=us.skill_id,
            slug=us.skill.slug,
            name=us.skill.name,
            category=us.skill.category,
            proficiency=us.proficiency,
            evidence_note=us.evidence_note,
        )
        for us in user_skills
    ]

    missing = compute_missing_fields(profile, len(skills_out))
    core_checks = [
        bool(profile.country),
        bool(profile.state),
        bool(profile.city),
        bool(profile.college),
        bool(profile.branch),
        bool(profile.degree),
        bool(profile.academic_year),
        bool(profile.interests),
        len(skills_out) > 0,
        bool(profile.career_goals),
    ]
    completion = int(round((sum(1 for c in core_checks if c) / len(core_checks)) * 100))

    return ProfileBundleResponse(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        profile=StudentProfileResponse.model_validate(profile),
        preferences=UserPreferenceResponse.model_validate(prefs),
        skills=skills_out,
        missing_for_eligibility=missing,
        completion_percent=completion,
    )


def update_student_profile(
    db: Session, user: User, payload: StudentProfileUpdate
) -> ProfileBundleResponse:
    profile, _ = ensure_profile_and_prefs(db, user)
    data = payload.model_dump(exclude_unset=True)
    if "full_name" in data and data["full_name"]:
        user.full_name = data.pop("full_name").strip()
    for field, value in data.items():
        if hasattr(profile, field):
            setattr(profile, field, value)
    db.commit()
    db.refresh(user)
    return get_profile_bundle(db, user)


def update_user_preferences(
    db: Session, user: User, payload: UserPreferenceUpdate
) -> ProfileBundleResponse:
    _, prefs = ensure_profile_and_prefs(db, user)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if hasattr(prefs, field):
            setattr(prefs, field, value)
    db.commit()
    return get_profile_bundle(db, user)


def add_or_update_user_skill(
    db: Session, user: User, payload: UserSkillInput
) -> ProfileBundleResponse:
    slug = slugify_skill(payload.skill_name)
    skill = db.scalar(select(Skill).where(Skill.slug == slug))
    if not skill:
        skill = Skill(slug=slug, name=payload.skill_name.strip(), category=payload.category)
        db.add(skill)
        db.flush()

    existing = db.scalar(
        select(UserSkill).where(UserSkill.user_id == user.id, UserSkill.skill_id == skill.id)
    )
    if existing:
        existing.proficiency = payload.proficiency
        existing.evidence_note = payload.evidence_note
    else:
        db.add(
            UserSkill(
                user_id=user.id,
                skill_id=skill.id,
                proficiency=payload.proficiency,
                evidence_note=payload.evidence_note,
            )
        )
    db.commit()
    return get_profile_bundle(db, user)


def remove_user_skill(db: Session, user: User, user_skill_id) -> ProfileBundleResponse:
    item = db.scalar(
        select(UserSkill).where(UserSkill.id == user_skill_id, UserSkill.user_id == user.id)
    )
    if not item:
        raise HTTPException(status_code=404, detail="Skill entry not found")
    db.delete(item)
    db.commit()
    return get_profile_bundle(db, user)

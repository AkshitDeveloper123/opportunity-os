from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.security import validate_public_http_url
from app.models.entities import (
    Achievement,
    LearningResource,
    LearningRoadmap,
    Opportunity,
    OpportunitySkill,
    StudentProfile,
    Task,
    Team,
    TeamMember,
    User,
    UserSkill,
)
from app.schemas.productivity import (
    AchievementCreate,
    AchievementResponse,
    LearningResourceInput,
    LearningResourceResponse,
    LearningResourceUpdate,
    LearningRoadmapCreate,
    LearningRoadmapResponse,
    LearningRoadmapUpdate,
    TeamCreate,
    TeamMemberAdd,
    TeamResponse,
)

# Strictly grounded official documentation URLs only (never fabricated video/course links)
GROUNDED_DOCS: dict[str, tuple[str, str]] = {
    "python": ("Official Python Documentation", "https://docs.python.org/3/tutorial/"),
    "fastapi": ("FastAPI Official Tutorial", "https://fastapi.tiangolo.com/tutorial/"),
    "react": ("React Official Learn Guide", "https://react.dev/learn"),
    "next-js": ("Next.js App Router Docs", "https://nextjs.org/docs/app"),
    "typescript": ("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html"),
    "docker": ("Docker Compose Getting Started", "https://docs.docker.com/compose/gettingstarted/"),
    "postgresql": ("PostgreSQL Official Tutorial", "https://www.postgresql.org/docs/current/tutorial.html"),
    "machine-learning": ("Scikit-learn User Guide", "https://scikit-learn.org/stable/user_guide.html"),
    "rust": ("The Rust Programming Language Book", "https://doc.rust-lang.org/book/"),
    "go": ("A Tour of Go (Official)", "https://go.dev/tour/welcome/1"),
}


def _roadmap_to_response(rm: LearningRoadmap) -> LearningRoadmapResponse:
    settings = get_settings()
    notice = (
        f"Generated with {settings.ai_provider.upper()} adapter."
        if rm.ai_generated
        else (
            "Deterministic template (provider-based AI generation is not enabled)."
            if not settings.is_ai_configured
            else "Deterministic preparation template."
        )
    )
    return LearningRoadmapResponse(
        id=rm.id,
        user_id=rm.user_id,
        opportunity_id=rm.opportunity_id,
        title=rm.title,
        template_days=rm.template_days,
        goal_summary=rm.goal_summary,
        known_skill_gaps=rm.known_skill_gaps or [],
        unknown_skill_checks=rm.unknown_skill_checks or [],
        milestones=rm.milestones or [],
        ai_generated=rm.ai_generated,
        ai_notice=notice,
        markdown_prompt_cache=rm.markdown_prompt_cache,
        resources=[LearningResourceResponse.model_validate(r) for r in (rm.resources or [])],
        created_at=rm.created_at,
        updated_at=rm.updated_at,
    )


def list_roadmaps(db: Session, user: User) -> list[LearningRoadmapResponse]:
    rows = db.scalars(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.resources))
        .where(LearningRoadmap.user_id == user.id)
        .order_by(LearningRoadmap.updated_at.desc())
    ).all()
    return [_roadmap_to_response(r) for r in rows]


def create_roadmap(
    db: Session, user: User, payload: LearningRoadmapCreate
) -> LearningRoadmapResponse:
    opp = None
    if payload.opportunity_id:
        opp = db.scalar(
            select(Opportunity)
            .options(selectinload(Opportunity.skills).selectinload(OpportunitySkill.skill))
            .where(Opportunity.id == payload.opportunity_id)
        )
        if not opp:
            raise HTTPException(status_code=404, detail="Opportunity not found")

    user_skills = db.scalars(
        select(UserSkill)
        .options(selectinload(UserSkill.skill))
        .where(UserSkill.user_id == user.id)
    ).all()
    user_skill_map = {us.skill.slug: us.proficiency for us in user_skills if us.skill}

    known_gaps: list[str] = []
    unknown_checks: list[str] = []
    grounded_suggestions: list[tuple[str, str, str]] = []

    if opp:
        for os in opp.skills or []:
            if not os.skill:
                continue
            prof = user_skill_map.get(os.skill.slug)
            if prof is None:
                known_gaps.append(f"{os.skill.name} ({os.requirement_level}, not in profile)")
            elif prof == "beginner":
                unknown_checks.append(f"Confirm readiness in {os.skill.name} (currently beginner)")
            if os.skill.slug in GROUNDED_DOCS:
                t, u = GROUNDED_DOCS[os.skill.slug]
                grounded_suggestions.append((t, u, "docs"))
        if not opp.skills:
            unknown_checks.append("Opportunity did not list explicit technical skills.")
    else:
        unknown_checks.append("General skill roadmap; add specific target skills as milestones.")

    days = payload.template_days
    if days == 3:
        milestones = [
            {
                "id": "d1",
                "day_label": "Day 1",
                "title": "Audit requirements, problem scope & starter repo",
                "estimated_hours": 3,
                "completed": False,
            },
            {
                "id": "d2",
                "day_label": "Day 2",
                "title": "Build core prototype & verify key integration",
                "estimated_hours": 5,
                "completed": False,
            },
            {
                "id": "d3",
                "day_label": "Day 3",
                "title": "Polish README, test edge cases & submit",
                "estimated_hours": 3,
                "completed": False,
            },
        ]
    elif days == 30:
        milestones = [
            {
                "id": "w1",
                "day_label": "Week 1",
                "title": "Foundations & core stack setup",
                "estimated_hours": 8,
                "completed": False,
            },
            {
                "id": "w2",
                "day_label": "Week 2",
                "title": "Hands-on mini-project closing primary skill gap",
                "estimated_hours": 10,
                "completed": False,
            },
            {
                "id": "w3",
                "day_label": "Week 3",
                "title": "Architecture refinement, testing & benchmark notes",
                "estimated_hours": 8,
                "completed": False,
            },
            {
                "id": "w4",
                "day_label": "Week 4",
                "title": "Portfolio documentation & application review",
                "estimated_hours": 6,
                "completed": False,
            },
        ]
    else:
        milestones = [
            {
                "id": "d12",
                "day_label": "Day 1–2",
                "title": "Study core requirements & close foundational skill gaps",
                "estimated_hours": 4,
                "completed": False,
            },
            {
                "id": "d35",
                "day_label": "Day 3–5",
                "title": "Implement focused practice build & verify tests",
                "estimated_hours": 6,
                "completed": False,
            },
            {
                "id": "d67",
                "day_label": "Day 6–7",
                "title": "Finalize submission assets & peer/mentor review",
                "estimated_hours": 3,
                "completed": False,
            },
        ]

    title = payload.title or (
        f"{days}-Day Prep: {opp.title}" if opp else f"{days}-Day Engineering Prep Plan"
    )
    rm = LearningRoadmap(
        user_id=user.id,
        opportunity_id=opp.id if opp else None,
        title=title[:240],
        template_days=days,
        goal_summary=payload.goal_summary
        or (f"Structured preparation for {opp.title}." if opp else "Personal study roadmap."),
        known_skill_gaps=known_gaps,
        unknown_skill_checks=unknown_checks,
        milestones=milestones,
        ai_generated=False,
    )
    db.add(rm)
    db.flush()

    if opp and opp.official_source_url:
        db.add(
            LearningResource(
                roadmap_id=rm.id,
                title=f"Official Opportunity Page: {opp.title}",
                url=opp.official_source_url,
                resource_type="docs",
                is_grounded=True,
            )
        )
    for res_title, res_url, res_type in grounded_suggestions[:4]:
        db.add(
            LearningResource(
                roadmap_id=rm.id,
                title=res_title,
                url=res_url,
                resource_type=res_type,
                is_grounded=True,
            )
        )

    db.commit()
    db.refresh(rm)
    return _roadmap_to_response(rm)


def update_roadmap(
    db: Session, user: User, roadmap_id: UUID, payload: LearningRoadmapUpdate
) -> LearningRoadmapResponse:
    rm = db.scalar(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.resources))
        .where(LearningRoadmap.id == roadmap_id, LearningRoadmap.user_id == user.id)
    )
    if not rm:
        raise HTTPException(status_code=404, detail="Roadmap not found")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(rm, k, v)
    db.commit()
    db.refresh(rm)
    return _roadmap_to_response(rm)


def add_learning_resource(
    db: Session, user: User, roadmap_id: UUID, payload: LearningResourceInput
) -> LearningRoadmapResponse:
    rm = db.scalar(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.resources))
        .where(LearningRoadmap.id == roadmap_id, LearningRoadmap.user_id == user.id)
    )
    if not rm:
        raise HTTPException(status_code=404, detail="Roadmap not found")

    cleaned_url = None
    if payload.url:
        ok, res = validate_public_http_url(payload.url)
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid resource URL: {res}")
        cleaned_url = res

    db.add(
        LearningResource(
            roadmap_id=rm.id,
            title=payload.title.strip(),
            url=cleaned_url,
            resource_type=payload.resource_type,
            notes=payload.notes,
            is_grounded=bool(cleaned_url),
        )
    )
    db.commit()
    db.refresh(rm)
    return _roadmap_to_response(rm)


def update_learning_resource(
    db: Session, user: User, roadmap_id: UUID, resource_id: UUID, payload: LearningResourceUpdate
) -> LearningRoadmapResponse:
    rm = db.scalar(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.resources))
        .where(LearningRoadmap.id == roadmap_id, LearningRoadmap.user_id == user.id)
    )
    if not rm:
        raise HTTPException(status_code=404, detail="Roadmap not found")
    res = next((r for r in rm.resources if r.id == resource_id), None)
    if not res:
        raise HTTPException(status_code=404, detail="Resource not found")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(res, k, v)
    db.commit()
    db.refresh(rm)
    return _roadmap_to_response(rm)


def export_roadmap_markdown(db: Session, user: User, roadmap_id: UUID) -> dict[str, str]:
    rm = db.scalar(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.resources))
        .where(LearningRoadmap.id == roadmap_id, LearningRoadmap.user_id == user.id)
    )
    if not rm:
        raise HTTPException(status_code=404, detail="Roadmap not found")

    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    lines = [
        f"# Study & Prep Context: {rm.title}",
        "",
        f"- Student: {user.full_name} ({profile.branch if profile else 'Engineering'}, "
        f"Year {profile.academic_year if profile and profile.academic_year else 'N/A'})",
        f"- Plan Horizon: {rm.template_days} days",
        f"- Goal: {rm.goal_summary or 'Prepare effectively and ship deliverables.'}",
        "",
        "## Known Skill Gaps",
        *([f"- {g}" for g in (rm.known_skill_gaps or [])] or ["- None identified"]),
        "",
        "## Unknown / To Verify",
        *([f"- {u}" for u in (rm.unknown_skill_checks or [])] or ["- None"]),
        "",
        "## Milestones",
        *[
            f"- [{'x' if m.get('completed') else ' '}] **{m.get('day_label')}**: "
            f"{m.get('title')} (~{m.get('estimated_hours', 2)}h)"
            for m in (rm.milestones or [])
        ],
        "",
        "## Grounded Resources",
        *[
            f"- [{r.title}]({r.url})" if r.url else f"- {r.title}"
            for r in (rm.resources or [])
        ],
        "",
        "## Portable Prompt",
        "Help me execute the next uncompleted milestone above with concrete exercises and "
        "verification steps suited to my current engineering year.",
    ]
    md = "\n".join(lines)
    rm.markdown_prompt_cache = md
    db.commit()
    return {"markdown": md}


def _team_to_response(db: Session, team: Team) -> TeamResponse:
    tasks_count = (
        db.scalar(select(func.count(Task.id)).where(Task.team_id == team.id)) or 0
    )
    return TeamResponse(
        id=team.id,
        owner_user_id=team.owner_user_id,
        opportunity_id=team.opportunity_id,
        opportunity_title=team.opportunity.title if team.opportunity else None,
        name=team.name,
        description=team.description,
        looking_for_roles=team.looking_for_roles or [],
        members=team.members or [],
        tasks_count=tasks_count,
        created_at=team.created_at,
    )


def list_teams(db: Session, user: User) -> list[TeamResponse]:
    teams = db.scalars(
        select(Team)
        .options(selectinload(Team.members), selectinload(Team.opportunity))
        .where(Team.owner_user_id == user.id)
        .order_by(Team.created_at.desc())
    ).all()
    return [_team_to_response(db, t) for t in teams]


def create_team(db: Session, user: User, payload: TeamCreate) -> TeamResponse:
    team = Team(
        owner_user_id=user.id,
        opportunity_id=payload.opportunity_id,
        name=payload.name.strip(),
        description=payload.description,
        looking_for_roles=payload.looking_for_roles,
    )
    db.add(team)
    db.flush()
    db.add(
        TeamMember(
            team_id=team.id,
            user_id=user.id,
            display_name=user.full_name,
            role="leader",
            invite_status="active",
        )
    )
    db.commit()
    db.refresh(team)
    return _team_to_response(db, team)


def add_team_member(
    db: Session, user: User, team_id: UUID, payload: TeamMemberAdd
) -> TeamResponse:
    team = db.scalar(
        select(Team)
        .options(selectinload(Team.members), selectinload(Team.opportunity))
        .where(Team.id == team_id, Team.owner_user_id == user.id)
    )
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    invite_status = "local_placeholder"
    display_name = payload.display_name.strip()
    if payload.user_id:
        target = db.get(User, payload.user_id)
        if not target:
            raise HTTPException(status_code=404, detail="Local user not found")
        display_name = target.full_name
        invite_status = "active"

    db.add(
        TeamMember(
            team_id=team.id,
            user_id=payload.user_id,
            display_name=display_name,
            role=payload.role,
            invite_status=invite_status,
            notes=payload.notes,
        )
    )
    db.commit()
    db.refresh(team)
    return _team_to_response(db, team)


def list_local_teammate_candidates(db: Session, current_user: User) -> list[dict[str, str]]:
    """Return safe public-within-workspace fields only (never expose emails or private data)."""
    users = db.scalars(
        select(User)
        .options(selectinload(User.profile))
        .where(User.id != current_user.id, User.is_active.is_(True), User.role == "student")
        .order_by(User.full_name.asc())
    ).all()
    return [
        {
            "id": str(u.id),
            "full_name": u.full_name,
            "branch": u.profile.branch if u.profile and u.profile.branch else "Engineering",
        }
        for u in users
    ]


def list_achievements(db: Session, user: User) -> list[AchievementResponse]:
    rows = db.scalars(
        select(Achievement)
        .where(Achievement.user_id == user.id)
        .order_by(Achievement.created_at.desc())
    ).all()
    return [AchievementResponse.model_validate(r) for r in rows]


def create_achievement(
    db: Session, user: User, payload: AchievementCreate
) -> AchievementResponse:
    if payload.credential_url:
        ok, msg = validate_public_http_url(payload.credential_url)
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid credential URL: {msg}")

    row = Achievement(
        user_id=user.id,
        opportunity_id=payload.opportunity_id,
        title=payload.title.strip(),
        issuer=payload.issuer.strip(),
        category=payload.category,
        achieved_on=payload.achieved_on,
        credential_url=payload.credential_url,
        description=payload.description,
        is_self_reported=True,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return AchievementResponse.model_validate(row)


def delete_achievement(db: Session, user: User, ach_id: UUID) -> dict[str, str]:
    row = db.scalar(
        select(Achievement).where(Achievement.id == ach_id, Achievement.user_id == user.id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Achievement not found")
    db.delete(row)
    db.commit()
    return {"deleted": str(ach_id)}


def export_profile_summary(db: Session, user: User) -> dict[str, str]:
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    skills = db.scalars(
        select(UserSkill)
        .options(selectinload(UserSkill.skill))
        .where(UserSkill.user_id == user.id)
    ).all()
    achievements = db.scalars(
        select(Achievement).where(Achievement.user_id == user.id)
    ).all()

    loc_str = ", ".join(p for p in [profile.city, profile.state, profile.country] if p)
    lines = [
        f"# {user.full_name} — OpportunityOS Engineering Summary",
        "",
        f"- Branch & Degree: {profile.degree or 'Engineering'} · {profile.branch or 'Unspecified'} "
        f"(Year {profile.academic_year or 'N/A'})",
        f"- Location: {loc_str or 'Unspecified'}",
        f"- Career Goals: {profile.career_goals or 'Not set'}",
        "",
        "## Technical Skills",
        *(
            [
                f"- **{us.skill.name}** ({us.proficiency})"
                + (f": {us.evidence_note}" if us.evidence_note else "")
                for us in skills
                if us.skill
            ]
            or ["- No skills recorded yet"]
        ),
        "",
        "## Achievements & Projects",
        *(
            [
                f"- **{a.title}** — {a.issuer} ({a.category})"
                + (f" [{a.achieved_on}]" if a.achieved_on else "")
                for a in achievements
            ]
            or ["- No achievements recorded yet"]
        ),
    ]
    return {"markdown": "\n".join(lines)}

import hashlib
import re
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import validate_public_http_url
from app.models.entities import (
    Application,
    AuditEvent,
    DismissedOpportunity,
    EligibilityAssessment,
    LearningResource,
    LearningRoadmap,
    Opportunity,
    OpportunityReport,
    OpportunityRequirement,
    OpportunitySkill,
    OpportunitySource,
    OpportunityTag,
    SavedOpportunity,
    StudentProfile,
    Task,
    User,
    UserPreference,
    UserSkill,
)
from app.schemas.opportunity import (
    EligibilityReportResponse,
    OpportunityDetailResponse,
    OpportunityListItem,
    OpportunityListResponse,
    OpportunityRequirementResponse,
    OpportunitySkillItem,
    ReportOpportunityRequest,
    SubmitOpportunityRequest,
)
from app.services.eligibility_service import (
    compute_urgency_label,
    evaluate_opportunity_for_student,
)


def _slugify(value: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return (base[:180] or "opportunity") + f"-{str(uuid4())[:8]}"


def _load_user_context(
    db: Session, user: User | None
) -> tuple[StudentProfile | None, UserPreference | None, list[UserSkill], set[UUID], set[UUID]]:
    if not user:
        return None, None, [], set(), set()

    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    prefs = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    skills = list(
        db.scalars(
            select(UserSkill)
            .options(selectinload(UserSkill.skill))
            .where(UserSkill.user_id == user.id)
        ).all()
    )
    saved_ids = set(
        db.scalars(
            select(SavedOpportunity.opportunity_id).where(SavedOpportunity.user_id == user.id)
        ).all()
    )
    dismissed_ids = set(
        db.scalars(
            select(DismissedOpportunity.opportunity_id).where(
                DismissedOpportunity.user_id == user.id
            )
        ).all()
    )
    return profile, prefs, skills, saved_ids, dismissed_ids


def _to_list_item(
    opp: Opportunity,
    report: EligibilityReportResponse,
    is_saved: bool,
    now: datetime,
) -> OpportunityListItem:
    _, is_expired = compute_urgency_label(opp, now)
    return OpportunityListItem(
        id=opp.id,
        title=opp.title,
        slug=opp.slug,
        summary=opp.summary,
        category=opp.category,
        organiser=opp.organiser,
        organiser_type=opp.organiser_type,
        mode=opp.mode,
        country=opp.country,
        country_code=opp.country_code,
        state=opp.state,
        city=opp.city,
        application_deadline_at=opp.application_deadline_at,
        event_start_at=opp.event_start_at,
        event_end_at=opp.event_end_at,
        timezone=opp.timezone,
        is_date_only=opp.is_date_only,
        is_free=opp.is_free,
        fee_amount=opp.fee_amount,
        stipend_text=opp.stipend_text,
        stipend_inr=opp.stipend_inr,
        prize_text=opp.prize_text,
        prize_inr=opp.prize_inr,
        team_size_min=opp.team_size_min,
        team_size_max=opp.team_size_max,
        beginner_friendly=opp.beginner_friendly,
        preparation_effort_hours=opp.preparation_effort_hours,
        official_source_url=opp.official_source_url,
        registration_url=opp.registration_url,
        source_platform=opp.source_platform,
        is_demo_data=opp.is_demo_data,
        is_picked=opp.is_picked,
        verification_status=opp.verification_status,
        is_expired=is_expired,
        last_checked_at=opp.last_checked_at,
        tags=[t.tag for t in (opp.tags or [])],
        skills=[
            OpportunitySkillItem(
                skill_id=os.skill_id,
                slug=os.skill.slug,
                name=os.skill.name,
                requirement_level=os.requirement_level,
            )
            for os in (opp.skills or [])
            if os.skill
        ],
        is_saved=is_saved,
        eligibility_status=report.status,
        relevance_score=report.relevance_score,
        urgency_label=report.urgency_label,
        reliability_label=report.reliability_label,
        match_reasons=report.match_reasons,
    )


def list_opportunities(
    db: Session,
    *,
    user: User | None,
    q: str | None = None,
    category: str | None = None,
    topic: str | None = None,
    country: str | None = None,
    state: str | None = None,
    city: str | None = None,
    mode: str | None = None,
    deadline_window: str | None = None,
    event_date_from: datetime | None = None,
    event_date_to: datetime | None = None,
    free_only: bool | None = None,
    has_stipend: bool | None = None,
    beginner_friendly: bool | None = None,
    source_platform: str | None = None,
    eligibility_status: str | None = None,
    include_expired: bool = False,
    saved_only: bool = False,
    sort: str = "relevance",
    page: int = 1,
    page_size: int = 12,
) -> OpportunityListResponse:
    now = datetime.now(UTC)
    profile, prefs, user_skills, saved_ids, dismissed_ids = _load_user_context(db, user)

    stmt = (
        select(Opportunity)
        .options(
            selectinload(Opportunity.tags),
            selectinload(Opportunity.requirements),
            selectinload(Opportunity.skills).selectinload(OpportunitySkill.skill),
        )
        .where(
            Opportunity.merged_into_id.is_(None),
            Opportunity.verification_status != "rejected",
        )
    )

    if not saved_only:
        stmt = stmt.where(Opportunity.verification_status != "pending_review")

    if saved_only:
        if not saved_ids:
            return OpportunityListResponse(
                items=[], total=0, page=page, page_size=page_size, has_more=False
            )
        stmt = stmt.where(Opportunity.id.in_(saved_ids))
    elif dismissed_ids:
        stmt = stmt.where(Opportunity.id.notin_(dismissed_ids))

    if q and q.strip():
        term = f"%{q.strip()}%"
        tag_subq = select(OpportunityTag.opportunity_id).where(OpportunityTag.tag.ilike(term))
        stmt = stmt.where(
            or_(
                Opportunity.title.ilike(term),
                Opportunity.organiser.ilike(term),
                Opportunity.summary.ilike(term),
                Opportunity.description.ilike(term),
                Opportunity.id.in_(tag_subq),
            )
        )

    if category and category != "all":
        cats = [c.strip() for c in category.split(",") if c.strip()]
        if cats:
            stmt = stmt.where(Opportunity.category.in_(cats))

    if topic and topic.strip():
        t_term = f"%{topic.strip()}%"
        tag_subq = select(OpportunityTag.opportunity_id).where(OpportunityTag.tag.ilike(t_term))
        skill_subq = (
            select(OpportunitySkill.opportunity_id)
            .join(OpportunitySkill.skill)
            .where(
                OpportunitySkill.skill.has(name=topic.strip())
                | OpportunitySkill.skill.has(slug=topic.strip().lower())
            )
        )
        stmt = stmt.where(or_(Opportunity.id.in_(tag_subq), Opportunity.id.in_(skill_subq)))

    if country and country.strip():
        stmt = stmt.where(Opportunity.country.ilike(f"%{country.strip()}%"))
    if state and state.strip():
        stmt = stmt.where(Opportunity.state.ilike(f"%{state.strip()}%"))
    if city and city.strip():
        stmt = stmt.where(Opportunity.city.ilike(f"%{city.strip()}%"))
    if mode and mode != "all":
        stmt = stmt.where(Opportunity.mode == mode)
    if free_only is True:
        stmt = stmt.where(Opportunity.is_free.is_(True))
    elif free_only is False:
        stmt = stmt.where(Opportunity.is_free.is_(False))
    if has_stipend is True:
        stmt = stmt.where(
            or_(Opportunity.stipend_inr.is_not(None), Opportunity.stipend_text.is_not(None))
        )
    if beginner_friendly is True:
        stmt = stmt.where(Opportunity.beginner_friendly.is_(True))
    if source_platform and source_platform != "all":
        stmt = stmt.where(Opportunity.source_platform == source_platform)
    if event_date_from:
        stmt = stmt.where(Opportunity.event_start_at >= event_date_from)
    if event_date_to:
        stmt = stmt.where(Opportunity.event_start_at <= event_date_to)

    if deadline_window == "closing_soon":
        stmt = stmt.where(
            and_(
                Opportunity.application_deadline_at.is_not(None),
                Opportunity.application_deadline_at >= now,
                Opportunity.application_deadline_at <= now + timedelta(days=7),
            )
        )
    elif deadline_window == "this_month":
        stmt = stmt.where(
            and_(
                Opportunity.application_deadline_at.is_not(None),
                Opportunity.application_deadline_at >= now,
                Opportunity.application_deadline_at <= now + timedelta(days=30),
            )
        )

    rows = db.scalars(stmt.order_by(Opportunity.created_at.desc(), Opportunity.id.asc())).all()

    evaluated: list[tuple[Opportunity, EligibilityReportResponse, bool]] = []
    for opp in rows:
        report = evaluate_opportunity_for_student(opp, profile, prefs, user_skills, now=now)
        _, is_expired = compute_urgency_label(opp, now)
        if not include_expired and not saved_only and is_expired:
            continue
        if eligibility_status and eligibility_status != "all":
            if report.status != eligibility_status:
                continue
        evaluated.append((opp, report, is_expired))

    # Deterministic sorting with id tie-breaker so pagination never duplicates items
    far_future = datetime(2099, 1, 1, tzinfo=UTC)
    epoch = datetime(1970, 1, 1, tzinfo=UTC)

    def _aware(dt: datetime | None, fallback: datetime) -> datetime:
        if dt is None:
            return fallback
        return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)

    if sort == "nearest_deadline":
        evaluated.sort(
            key=lambda row: (
                row[2],
                _aware(row[0].application_deadline_at, far_future),
                str(row[0].id),
            )
        )
    elif sort == "recently_added":
        evaluated.sort(
            key=lambda row: (-_aware(row[0].created_at, epoch).timestamp(), str(row[0].id))
        )
    elif sort == "event_date":
        evaluated.sort(
            key=lambda row: (_aware(row[0].event_start_at, far_future), str(row[0].id))
        )
    elif sort == "source_freshness":
        evaluated.sort(
            key=lambda row: (
                -_aware(row[0].last_checked_at or row[0].updated_at, epoch).timestamp(),
                str(row[0].id),
            )
        )
    else:
        # Relevance ranking: non-expired first, avoid pushing not_eligible above eligible,
        # sort by relevance_score descending, then nearest deadline, then id.
        elig_rank = {"eligible": 0, "likely_eligible": 1, "uncertain": 2, "not_eligible": 3}
        evaluated.sort(
            key=lambda row: (
                row[2],
                1 if row[1].status == "not_eligible" else 0,
                -row[1].relevance_score,
                elig_rank.get(row[1].status, 3),
                _aware(row[0].application_deadline_at, far_future),
                str(row[0].id),
            )
        )

    total = len(evaluated)
    start = (page - 1) * page_size
    end = start + page_size
    page_rows = evaluated[start:end]

    items = [
        _to_list_item(opp, report, opp.id in saved_ids, now)
        for opp, report, _ in page_rows
    ]
    return OpportunityListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        has_more=end < total,
    )


def get_opportunity_detail(
    db: Session, opp_id: UUID, user: User | None
) -> OpportunityDetailResponse:
    opp = db.scalar(
        select(Opportunity)
        .options(
            selectinload(Opportunity.tags),
            selectinload(Opportunity.requirements),
            selectinload(Opportunity.skills).selectinload(OpportunitySkill.skill),
        )
        .where(Opportunity.id == opp_id)
    )
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    now = datetime.now(UTC)
    profile, prefs, user_skills, saved_ids, _ = _load_user_context(db, user)
    report = evaluate_opportunity_for_student(opp, profile, prefs, user_skills, now=now)

    # Persist snapshot for authenticated student
    if user:
        existing_eval = db.scalar(
            select(EligibilityAssessment).where(
                EligibilityAssessment.user_id == user.id,
                EligibilityAssessment.opportunity_id == opp.id,
            )
        )
        if existing_eval:
            existing_eval.status = report.status
            existing_eval.relevance_score = report.relevance_score
            existing_eval.urgency_label = report.urgency_label
            existing_eval.reliability_label = report.reliability_label
            existing_eval.effort_hours = report.effort_hours
            existing_eval.passed_reasons = report.passed_reasons
            existing_eval.failed_reasons = report.failed_reasons
            existing_eval.unknown_reasons = report.unknown_reasons
            existing_eval.match_reasons = report.match_reasons
            existing_eval.score_breakdown = report.score_breakdown.model_dump()
            existing_eval.computed_at = now
        else:
            db.add(
                EligibilityAssessment(
                    user_id=user.id,
                    opportunity_id=opp.id,
                    status=report.status,
                    relevance_score=report.relevance_score,
                    urgency_label=report.urgency_label,
                    reliability_label=report.reliability_label,
                    effort_hours=report.effort_hours,
                    passed_reasons=report.passed_reasons,
                    failed_reasons=report.failed_reasons,
                    unknown_reasons=report.unknown_reasons,
                    match_reasons=report.match_reasons,
                    score_breakdown=report.score_breakdown.model_dump(),
                    computed_at=now,
                )
            )
        db.commit()

    base = _to_list_item(opp, report, opp.id in saved_ids, now)
    req_resp = (
        OpportunityRequirementResponse.model_validate(opp.requirements)
        if opp.requirements
        else None
    )
    return OpportunityDetailResponse(
        **base.model_dump(),
        description=opp.description,
        venue=opp.venue,
        application_open_at=opp.application_open_at,
        temporal_precision=opp.temporal_precision,
        requirements=req_resp,
        eligibility_report=report,
        created_at=opp.created_at,
        updated_at=opp.updated_at,
    )


def save_opportunity(db: Session, user: User, opp_id: UUID) -> dict[str, str | bool]:
    opp = db.get(Opportunity, opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    existing = db.scalar(
        select(SavedOpportunity).where(
            SavedOpportunity.user_id == user.id, SavedOpportunity.opportunity_id == opp_id
        )
    )
    if not existing:
        db.add(SavedOpportunity(user_id=user.id, opportunity_id=opp_id))
        db.commit()
    return {"saved": True, "opportunity_id": str(opp_id)}


def unsave_opportunity(db: Session, user: User, opp_id: UUID) -> dict[str, str | bool]:
    existing = db.scalar(
        select(SavedOpportunity).where(
            SavedOpportunity.user_id == user.id, SavedOpportunity.opportunity_id == opp_id
        )
    )
    if existing:
        db.delete(existing)
        db.commit()
    return {"saved": False, "opportunity_id": str(opp_id)}


def dismiss_opportunity(
    db: Session, user: User, opp_id: UUID, reason: str = "hidden"
) -> dict[str, str | bool]:
    opp = db.get(Opportunity, opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    existing = db.scalar(
        select(DismissedOpportunity).where(
            DismissedOpportunity.user_id == user.id,
            DismissedOpportunity.opportunity_id == opp_id,
        )
    )
    if not existing:
        db.add(DismissedOpportunity(user_id=user.id, opportunity_id=opp_id, reason=reason))
        db.commit()
    return {"dismissed": True, "opportunity_id": str(opp_id)}


def report_opportunity(
    db: Session, user: User, opp_id: UUID, payload: ReportOpportunityRequest
) -> dict[str, str]:
    opp = db.get(Opportunity, opp_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    report = OpportunityReport(
        opportunity_id=opp_id,
        reporter_user_id=user.id,
        reason=payload.reason,
        details=payload.details,
        status="open",
    )
    db.add(report)
    db.add(
        AuditEvent(
            actor_user_id=user.id,
            event_type="opportunity.reported",
            entity_type="opportunity",
            entity_id=str(opp_id),
            details={"reason": payload.reason},
        )
    )
    db.commit()
    return {"status": "reported", "report_id": str(report.id)}


def submit_opportunity(
    db: Session, user: User, payload: SubmitOpportunityRequest
) -> OpportunityDetailResponse:
    ok_src, cleaned_src = validate_public_http_url(payload.official_source_url)
    if not ok_src:
        raise HTTPException(status_code=400, detail=f"Invalid source URL: {cleaned_src}")

    cleaned_reg = cleaned_src
    if payload.registration_url:
        ok_reg, reg_val = validate_public_http_url(payload.registration_url)
        if not ok_reg:
            raise HTTPException(status_code=400, detail=f"Invalid registration URL: {reg_val}")
        cleaned_reg = reg_val

    manual_src = db.scalar(select(OpportunitySource).where(OpportunitySource.key == "manual"))
    fingerprint = hashlib.sha256(
        f"manual|{payload.title.lower()}|{cleaned_src}".encode()
    ).hexdigest()[:32]

    status = "verified" if user.role == "admin" else "pending_review"
    opp = Opportunity(
        title=payload.title.strip(),
        slug=_slugify(payload.title),
        summary=payload.summary.strip(),
        description=(payload.description or payload.summary).strip(),
        category=payload.category,
        organiser=payload.organiser.strip(),
        mode=payload.mode,
        country=payload.country,
        state=payload.state,
        city=payload.city,
        application_deadline_at=payload.application_deadline_at,
        event_start_at=payload.event_start_at,
        is_free=payload.is_free,
        fee_amount=payload.fee_amount,
        official_source_url=cleaned_src,
        registration_url=cleaned_reg,
        source_platform="Manual Submission",
        source_id=manual_src.id if manual_src else None,
        raw_record_hash=fingerprint,
        dedup_fingerprint=fingerprint,
        is_demo_data=False,
        verification_status=status,
        submitted_by_user_id=user.id,
        last_checked_at=datetime.now(UTC),
    )
    db.add(opp)
    db.flush()

    for tag in payload.tags[:12]:
        clean_tag = tag.strip().lower()
        if clean_tag:
            db.add(OpportunityTag(opportunity_id=opp.id, tag=clean_tag))

    db.add(
        OpportunityRequirement(
            opportunity_id=opp.id,
            eligible_countries=[payload.country] if payload.country else None,
            open_to_all_countries=None,
            source_eligibility_text=payload.source_eligibility_text,
        )
    )
    db.add(
        AuditEvent(
            actor_user_id=user.id,
            event_type="opportunity.submitted",
            entity_type="opportunity",
            entity_id=str(opp.id),
            details={"verification_status": status},
        )
    )
    db.commit()
    return get_opportunity_detail(db, opp.id, user)


def prepare_for_opportunity(
    db: Session, user: User, opp_id: UUID, template_days: int = 7
) -> dict[str, str]:
    """Create a tailored preparation roadmap, starter tasks, and application tracker entry."""
    opp = db.scalar(
        select(Opportunity)
        .options(selectinload(Opportunity.skills).selectinload(OpportunitySkill.skill))
        .where(Opportunity.id == opp_id)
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
    for os in opp.skills or []:
        if not os.skill:
            continue
        prof = user_skill_map.get(os.skill.slug)
        if prof is None:
            known_gaps.append(f"{os.skill.name} ({os.requirement_level}, not in your profile)")
        elif prof == "beginner" and os.requirement_level == "required":
            unknown_checks.append(f"Strengthen {os.skill.name} beyond beginner level")

    if not opp.skills:
        unknown_checks.append("Listing did not specify required technical skills; confirm scope.")

    # Reuse existing roadmap if already created for this opportunity
    roadmap = db.scalar(
        select(LearningRoadmap).where(
            LearningRoadmap.user_id == user.id,
            LearningRoadmap.opportunity_id == opp.id,
        )
    )
    if not roadmap:
        milestones = [
            {
                "id": "m1",
                "day_label": "Day 1" if template_days == 3 else "Day 1–2",
                "title": f"Review rules, judging criteria & requirements for {opp.title}",
                "estimated_hours": 2,
                "completed": False,
            },
            {
                "id": "m2",
                "day_label": "Day 2" if template_days == 3 else "Mid-sprint",
                "title": (
                    f"Close skill gaps: {', '.join(known_gaps[:2])}"
                    if known_gaps
                    else "Prototype core project architecture & environment"
                ),
                "estimated_hours": max(3, (opp.preparation_effort_hours or 6) // 2),
                "completed": False,
            },
            {
                "id": f"Day {template_days}",
                "day_label": f"Day {template_days}",
                "title": "Finalize registration details, demo repo, and submission checklist",
                "estimated_hours": 2,
                "completed": False,
            },
        ]
        roadmap = LearningRoadmap(
            user_id=user.id,
            opportunity_id=opp.id,
            title=f"{template_days}-Day Prep: {opp.title}",
            template_days=template_days,
            goal_summary=f"Structured preparation plan for {opp.title} ({opp.organiser}).",
            known_skill_gaps=known_gaps,
            unknown_skill_checks=unknown_checks,
            milestones=milestones,
            ai_generated=False,
        )
        db.add(roadmap)
        db.flush()

        if opp.official_source_url:
            db.add(
                LearningResource(
                    roadmap_id=roadmap.id,
                    title=f"Official Listing: {opp.title}",
                    url=opp.official_source_url,
                    resource_type="docs",
                    is_grounded=True,
                )
            )

    app_record = db.scalar(
        select(Application).where(
            Application.user_id == user.id, Application.opportunity_id == opp.id
        )
    )
    if not app_record:
        app_record = Application(
            user_id=user.id,
            opportunity_id=opp.id,
            status="preparing",
            next_action=f"Review eligibility and start {template_days}-day prep roadmap",
            next_action_due_at=opp.application_deadline_at,
            external_link=opp.registration_url or opp.official_source_url,
        )
        db.add(app_record)
        db.flush()

    existing_task = db.scalar(
        select(Task).where(Task.user_id == user.id, Task.opportunity_id == opp.id)
    )
    if not existing_task:
        db.add(
            Task(
                user_id=user.id,
                opportunity_id=opp.id,
                application_id=app_record.id,
                title=f"Prepare submission for {opp.title}",
                description=(
                    "Review eligibility criteria, set up starter project, and track deadline."
                ),
                category="prep",
                priority="high",
                status="todo",
                due_at=opp.application_deadline_at,
                is_date_only=opp.is_date_only,
                estimated_minutes=120,
            )
        )

    db.commit()
    return {
        "roadmap_id": str(roadmap.id),
        "application_id": str(app_record.id),
        "opportunity_id": str(opp.id),
    }

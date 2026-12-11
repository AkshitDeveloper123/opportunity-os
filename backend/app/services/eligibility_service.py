from datetime import UTC, datetime
from uuid import uuid4

from app.models.entities import (
    Opportunity,
    StudentProfile,
    UserPreference,
    UserSkill,
)
from app.schemas.opportunity import EligibilityReportResponse, ScoreBreakdown


def _norm(value: str | None) -> str:
    return (value or "").strip().lower()


def _as_aware_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def compute_urgency_label(opp: Opportunity, now: datetime | None = None) -> tuple[str, bool]:
    now = now or datetime.now(UTC)
    deadline = _as_aware_utc(opp.application_deadline_at)
    event_end = _as_aware_utc(opp.event_end_at)
    event_start = _as_aware_utc(opp.event_start_at)

    if opp.verification_status == "expired":
        return "Expired", True
    if deadline and deadline < now:
        return "Applications closed", True
    if not deadline and event_end and event_end < now:
        return "Event ended", True
    if not deadline and not event_end and event_start and event_start < now:
        return "Event passed", True

    target = deadline or event_start
    if not target:
        return "Deadline unknown", False

    days = (target - now).total_seconds() / 86400
    if days <= 3:
        return f"Closing in {max(1, int(round(days)))}d", False
    if days <= 10:
        return f"Due in {int(round(days))}d", False
    if days <= 30:
        return f"{int(round(days))}d left", False
    return "Upcoming (>30d)", False


def compute_reliability_label(opp: Opportunity) -> str:
    if opp.is_demo_data or opp.verification_status == "sample":
        return "Sample listing (illustrative)"
    if opp.verification_status == "verified":
        return f"Verified via {opp.source_platform}"
    if opp.verification_status == "pending_review":
        return "Pending admin review"
    if opp.verification_status == "expired":
        return "Expired listing"
    return f"Unverified ({opp.source_platform})"


def evaluate_opportunity_for_student(
    opp: Opportunity,
    profile: StudentProfile | None,
    prefs: UserPreference | None,
    user_skills: list[UserSkill] | None = None,
    now: datetime | None = None,
) -> EligibilityReportResponse:
    """
    Deterministically evaluate hard eligibility separately from soft relevance score.

    Rules:
    - Missing student profile fields or missing listing requirements NEVER become 'eligible'.
    - An empty or null country list on an opportunity produces 'uncertain', not 'eligible'.
    - A known hard exclusion yields 'not_eligible' with explicit failure reasons.
    """
    now = now or datetime.now(UTC)
    passed: list[str] = []
    failed: list[str] = []
    unknown: list[str] = []
    missing_fields: list[str] = []

    req = opp.requirements
    _, is_expired = compute_urgency_label(opp, now)
    if is_expired:
        failed.append("Application deadline or event window has already passed.")

    if req is None:
        unknown.append("Source did not provide structured eligibility requirements.")
    else:
        # 1. Country eligibility
        if req.open_to_all_countries is True:
            passed.append("Explicitly open internationally across countries.")
        elif req.eligible_countries and len(req.eligible_countries) > 0:
            allowed_c = {_norm(c) for c in req.eligible_countries}
            if not profile or not profile.country:
                unknown.append("Country eligibility exists, but your profile country is unset.")
                missing_fields.append("country")
            elif _norm(profile.country) in allowed_c:
                passed.append(f"Country matches requirement ({profile.country}).")
            else:
                failed.append(
                    f"Restricted to {', '.join(req.eligible_countries)}; "
                    f"your profile lists {profile.country}."
                )
        else:
            unknown.append("Eligible country / jurisdiction is not specified by the source.")

        # 2. State & city restrictions (mostly in-person / regional)
        if req.eligible_states and len(req.eligible_states) > 0:
            allowed_s = {_norm(s) for s in req.eligible_states}
            if not profile or not profile.state:
                unknown.append(
                    f"Restricted to state(s) {', '.join(req.eligible_states)}, "
                    "but your state is unset."
                )
                missing_fields.append("state")
            elif _norm(profile.state) in allowed_s:
                passed.append(f"State matches ({profile.state}).")
            else:
                failed.append(
                    f"Restricted to state(s) {', '.join(req.eligible_states)}; "
                    f"profile lists {profile.state}."
                )

        if req.eligible_cities and len(req.eligible_cities) > 0:
            allowed_cities = {_norm(c) for c in req.eligible_cities}
            if not profile or not profile.city:
                unknown.append(
                    f"Restricted to city/cities {', '.join(req.eligible_cities)}, "
                    "but your city is unset."
                )
                missing_fields.append("city")
            elif _norm(profile.city) in allowed_cities:
                passed.append(f"City matches ({profile.city}).")
            else:
                failed.append(
                    f"Restricted to {', '.join(req.eligible_cities)}; "
                    f"profile lists {profile.city}."
                )

        # 3. Nationality (only checked when explicitly required)
        if req.required_nationalities and len(req.required_nationalities) > 0:
            allowed_n = {_norm(n) for n in req.required_nationalities}
            if not profile or not profile.nationality:
                unknown.append(
                    f"Nationality requirement ({', '.join(req.required_nationalities)}) "
                    "cannot be verified without optional nationality in your profile."
                )
                missing_fields.append("nationality")
            elif _norm(profile.nationality) in allowed_n:
                passed.append(f"Nationality matches ({profile.nationality}).")
            else:
                failed.append(
                    f"Requires nationality: {', '.join(req.required_nationalities)}."
                )

        # 4. Age bounds
        if req.min_age is not None or req.max_age is not None:
            if not profile or profile.age is None:
                bounds = []
                if req.min_age is not None:
                    bounds.append(f"min {req.min_age}")
                if req.max_age is not None:
                    bounds.append(f"max {req.max_age}")
                unknown.append(
                    f"Age limit ({', '.join(bounds)}) cannot be verified without your age."
                )
                missing_fields.append("age")
            else:
                age_ok = True
                if req.min_age is not None and profile.age < req.min_age:
                    failed.append(f"Minimum age is {req.min_age}; profile age is {profile.age}.")
                    age_ok = False
                if req.max_age is not None and profile.age > req.max_age:
                    failed.append(f"Maximum age is {req.max_age}; profile age is {profile.age}.")
                    age_ok = False
                if age_ok:
                    passed.append(f"Age ({profile.age}) is within allowed bounds.")

        # 5. Degree, branch, academic year
        if req.allowed_degrees and len(req.allowed_degrees) > 0:
            allowed_d = {_norm(d) for d in req.allowed_degrees}
            if not profile or not profile.degree:
                unknown.append(
                    f"Allowed degrees ({', '.join(req.allowed_degrees)}) require your degree."
                )
                missing_fields.append("degree")
            elif _norm(profile.degree) in allowed_d:
                passed.append(f"Degree matches ({profile.degree}).")
            else:
                failed.append(
                    f"Restricted to degrees: {', '.join(req.allowed_degrees)}."
                )

        if req.allowed_branches and len(req.allowed_branches) > 0:
            allowed_b = {_norm(b) for b in req.allowed_branches}
            if not profile or not profile.branch:
                unknown.append(
                    f"Branch restriction ({', '.join(req.allowed_branches)}) "
                    "requires your engineering branch."
                )
                missing_fields.append("branch")
            elif _norm(profile.branch) in allowed_b:
                passed.append(f"Engineering branch matches ({profile.branch}).")
            else:
                failed.append(
                    f"Restricted to branches: {', '.join(req.allowed_branches)}; "
                    f"yours is {profile.branch}."
                )

        if req.min_academic_year is not None or req.max_academic_year is not None:
            if not profile or profile.academic_year is None:
                unknown.append(
                    "Academic year rule cannot be verified until your academic year is set."
                )
                missing_fields.append("academic_year")
            else:
                yr_ok = True
                if req.min_academic_year and profile.academic_year < req.min_academic_year:
                    failed.append(
                        f"Requires academic year {req.min_academic_year}+; "
                        f"you are in Year {profile.academic_year}."
                    )
                    yr_ok = False
                if req.max_academic_year and profile.academic_year > req.max_academic_year:
                    failed.append(
                        f"Restricted up to Year {req.max_academic_year}; "
                        f"you are in Year {profile.academic_year}."
                    )
                    yr_ok = False
                if yr_ok:
                    passed.append(f"Academic year (Year {profile.academic_year}) qualifies.")

        # 6. Student-only check
        if req.student_only is True:
            if profile and (profile.college or profile.degree or profile.academic_year):
                passed.append("Enrolled student status matches student-only rule.")
            else:
                unknown.append("Student-only event; complete college or degree in your profile.")
                missing_fields.append("college")

        # 7. Informational soft/optional unknowns (missing age/year rules on listing)
        has_missing_listing_age_year = (
            req.min_age is None
            and req.max_age is None
            and req.min_academic_year is None
            and req.max_academic_year is None
        )
        if req.team_required is True:
            min_t = opp.team_size_min or 2
            max_t = opp.team_size_max or 4
            passed.append(f"Team participation required ({min_t}–{max_t} members).")
    # Determine eligibility state strictly
    if failed:
        status = "not_eligible"
    elif unknown:
        status = "uncertain"
    elif req is not None and has_missing_listing_age_year and passed:
        # Hard criteria that ARE specified passed (e.g., country, mode, student_only),
        # while listing omitted explicit age/year bounds -> likely_eligible (transparent note).
        unknown.append("Organiser did not state explicit age or academic-year bounds.")
        status = "likely_eligible"
    elif passed:
        status = "eligible"
    else:
        status = "uncertain"

    # --- Relevance Scoring (separate from Eligibility!) ---
    match_reasons: list[str] = []
    cat_pts = 0
    topic_pts = 0
    skill_pts = 0
    mode_pts = 0
    loc_pts = 0
    cost_pts = 0
    beginner_pts = 0

    pref_cats = {_norm(c) for c in ((prefs.preferred_categories or []) if prefs else [])}
    if not pref_cats or _norm(opp.category) in pref_cats:
        cat_pts = 20 if pref_cats else 10
        if pref_cats:
            match_reasons.append(f"Matches your preferred category ({opp.category}).")

    opp_tags = {_norm(t.tag) for t in (opp.tags or [])}
    user_interests = {_norm(i) for i in ((profile.interests or []) if profile else [])}
    topic_overlap = sorted(opp_tags & user_interests)
    if topic_overlap:
        topic_pts = min(20, 8 + len(topic_overlap) * 6)
        match_reasons.append(f"Topic alignment: {', '.join(topic_overlap[:3])}.")
    elif opp.category == "hackathon" and user_interests:
        topic_pts = 5

    user_skill_names = {_norm(us.skill.name) for us in (user_skills or []) if us.skill}
    opp_skill_names = {_norm(os.skill.name) for os in (opp.skills or []) if os.skill}
    skill_overlap = sorted(user_skill_names & opp_skill_names)
    if skill_overlap:
        skill_pts = min(25, 10 + len(skill_overlap) * 5)
        match_reasons.append(f"Matches your skills: {', '.join(skill_overlap[:4])}.")
    elif not opp_skill_names:
        skill_pts = 10

    pref_modes = {_norm(m) for m in ((prefs.preferred_modes or []) if prefs else [])}
    if not pref_modes or _norm(opp.mode) in pref_modes:
        mode_pts = 15 if pref_modes else 8
        if pref_modes:
            match_reasons.append(f"Matches your mode preference ({opp.mode.replace('_', ' ')}).")

    if opp.mode == "online":
        loc_pts = 10
    elif profile and profile.city and opp.city and _norm(profile.city) == _norm(opp.city):
        loc_pts = 10
        match_reasons.append(f"Located in your city ({opp.city}).")
    elif (
        profile and profile.country and opp.country and _norm(profile.country) == _norm(opp.country)
    ):
        loc_pts = 6

    if prefs and prefs.free_only is True:
        if opp.is_free is True:
            cost_pts = 5
            match_reasons.append("Free entry matches your cost preference.")
    elif opp.is_free is True:
        cost_pts = 5

    if opp.beginner_friendly is True and profile and (profile.academic_year or 2) <= 2:
        beginner_pts = 5
        match_reasons.append("Beginner-friendly track suits early-year undergraduates.")
    elif opp.beginner_friendly is True:
        beginner_pts = 3

    total_score = min(
        100, cat_pts + topic_pts + skill_pts + mode_pts + loc_pts + cost_pts + beginner_pts
    )
    if not match_reasons:
        match_reasons.append(
            "Shown in Explore so you do not miss opportunities outside narrow preferences."
        )

    urgency_label, _ = compute_urgency_label(opp, now)
    reliability_label = compute_reliability_label(opp)

    return EligibilityReportResponse(
        opportunity_id=opp.id or uuid4(),
        status=status,
        relevance_score=total_score,
        urgency_label=urgency_label,
        reliability_label=reliability_label,
        effort_hours=opp.preparation_effort_hours,
        passed_reasons=passed,
        failed_reasons=failed,
        unknown_reasons=unknown,
        match_reasons=match_reasons,
        score_breakdown=ScoreBreakdown(
            category_fit=cat_pts,
            interests_and_topics=topic_pts,
            skills_overlap=skill_pts,
            mode_fit=mode_pts,
            location_fit=loc_pts,
            cost_and_stipend_fit=cost_pts,
            beginner_fit=beginner_pts,
            total=total_score,
        ),
        missing_profile_fields=sorted(set(missing_fields)),
        computed_at=now,
    )

import argparse
import hashlib
import json
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.entities import (
    Achievement,
    Application,
    CalendarEvent,
    InboxItem,
    LearningResource,
    LearningRoadmap,
    Notification,
    Opportunity,
    OpportunityRequirement,
    OpportunitySkill,
    OpportunitySource,
    OpportunityTag,
    SavedOpportunity,
    Skill,
    StudentProfile,
    Task,
    TaskSubtask,
    Team,
    TeamMember,
    User,
    UserPreference,
    UserSkill,
)
from app.services.profile_service import slugify_skill

SKILLS_CATALOG = [
    ("Python", "programming"),
    ("TypeScript", "programming"),
    ("React", "web"),
    ("Next.js", "web"),
    ("FastAPI", "web"),
    ("Machine Learning", "ai_ml"),
    ("Generative AI", "ai_ml"),
    ("Computer Vision", "ai_ml"),
    ("Embedded Systems", "hardware"),
    ("ROS2 / Robotics", "hardware"),
    ("Docker", "systems"),
    ("PostgreSQL", "systems"),
    ("Rust", "programming"),
    ("Go", "programming"),
    ("Figma", "design"),
    ("Data Analysis", "ai_ml"),
]


def _get_or_create_skill(db: Session, name: str, category: str = "general") -> Skill:
    slug = slugify_skill(name)
    existing = db.scalar(select(Skill).where(Skill.slug == slug))
    if existing:
        return existing
    skill = Skill(slug=slug, name=name, category=category)
    db.add(skill)
    db.flush()
    return skill


def _ensure_user(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str,
    role: str,
) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user:
        return user
    user = User(
        email=email,
        password_hash=hash_password(password),
        full_name=full_name,
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def seed_database(db: Session) -> dict[str, int]:
    settings = get_settings()
    now = datetime.now(UTC)
    counts = {"users": 0, "sources": 0, "opportunities": 0}

    # 1. Skills catalog
    skill_map: dict[str, Skill] = {}
    for s_name, s_cat in SKILLS_CATALOG:
        skill_map[s_name] = _get_or_create_skill(db, s_name, s_cat)

    # 2. Demo student, teammates, and admin (dev only)
    student = _ensure_user(
        db,
        email="student@opportunityos.local",
        password=settings.demo_student_password,
        full_name="Aarav Sharma",
        role="student",
    )
    teammate_1 = _ensure_user(
        db,
        email="priya@opportunityos.local",
        password=settings.demo_student_password,
        full_name="Priya Nair",
        role="student",
    )
    teammate_2 = _ensure_user(
        db,
        email="rohan@opportunityos.local",
        password=settings.demo_student_password,
        full_name="Rohan Verma",
        role="student",
    )
    admin = _ensure_user(
        db,
        email="admin@opportunityos.local",
        password=settings.demo_admin_password,
        full_name="OpportunityOS Admin",
        role="admin",
    )
    counts["users"] = 4

    # Profiles & preferences for demo student
    if not db.scalar(select(StudentProfile).where(StudentProfile.user_id == student.id)):
        db.add(
            StudentProfile(
                user_id=student.id,
                country="India",
                state="Karnataka",
                city="Bengaluru",
                nationality=None,  # Deliberately unset initially to demonstrate optionality
                college="Bengaluru Institute of Engineering (Sample)",
                branch="CSE",
                degree="B.Tech",
                academic_year=3,
                semester=5,
                age=None,  # Deliberately unset so age-gated listings trigger 'uncertain'
                interests=["ai", "backend", "open_source", "climate", "robotics"],
                career_goals="Build reliable AI developer tools and ship impactful products.",
                weekly_availability_hours=12,
                bio="Third-year CSE undergraduate focused on Python, FastAPI, and applied AI.",
                onboarding_completed=True,
            )
        )

    if not db.scalar(select(UserPreference).where(UserPreference.user_id == student.id)):
        db.add(
            UserPreference(
                user_id=student.id,
                preferred_categories=["hackathon", "internship", "open_source", "research"],
                preferred_modes=["online", "hybrid", "in_person"],
                preferred_locations=["Bengaluru", "Karnataka", "India"],
                preferred_radius_km=50,
                free_only=True,
                min_stipend_inr=15000,
                notification_categories=["deadline", "match", "task", "sync"],
                notification_frequency="daily",
                digest_enabled=True,
                email_notifications_enabled=False,
                quiet_hours_start="22:30",
                quiet_hours_end="07:00",
                timezone="Asia/Kolkata",
            )
        )

    # Skills for demo student
    existing_user_skills = db.scalars(
        select(UserSkill).where(UserSkill.user_id == student.id)
    ).all()
    if not existing_user_skills:
        for s_name, prof, note in [
            ("Python", "advanced", "Built REST backends and data pipelines"),
            ("FastAPI", "intermediate", "Course project API services"),
            ("React", "intermediate", "Student club portal frontend"),
            ("Machine Learning", "beginner", "Completed intro ML lab"),
            ("PostgreSQL", "intermediate", "Schema modeling & queries"),
        ]:
            db.add(
                UserSkill(
                    user_id=student.id,
                    skill_id=skill_map[s_name].id,
                    proficiency=prof,
                    evidence_note=note,
                )
            )

    for extra_user, branch, city in [
        (teammate_1, "AI/DS", "Bengaluru"),
        (teammate_2, "ECE", "Pune"),
        (admin, "CSE", "Bengaluru"),
    ]:
        if not db.scalar(select(StudentProfile).where(StudentProfile.user_id == extra_user.id)):
            db.add(
                StudentProfile(
                    user_id=extra_user.id,
                    country="India",
                    state="Karnataka" if city == "Bengaluru" else "Maharashtra",
                    city=city,
                    branch=branch,
                    degree="B.Tech",
                    academic_year=3,
                    onboarding_completed=True,
                )
            )
        if not db.scalar(select(UserPreference).where(UserPreference.user_id == extra_user.id)):
            db.add(UserPreference(user_id=extra_user.id))

    # 3. Opportunity Sources
    sources_spec = [
        {
            "key": "sample",
            "name": "Illustrative Sample Catalogue",
            "base_url": "https://example.invalid/opportunityos-samples",
            "api_url": None,
            "is_enabled": True,
            "requires_api_key": False,
            "rate_limit_info": "Local fictional seed dataset (marked Sample listing)",
            "attribution_text": "Illustrative fictional records seeded for local exploration.",
        },
        {
            "key": "hackalendar",
            "name": "Hackalendar",
            "base_url": "https://hackalendar.com",
            "api_url": settings.hackalendar_api_url,
            "is_enabled": settings.hackalendar_enabled,
            "requires_api_key": False,
            "rate_limit_info": "Public cached JSON feed (respectful periodic sync)",
            "attribution_text": "Public hackathon metadata provided as-is by Hackalendar.",
        },
        {
            "key": "brabble",
            "name": "Brabble Listings API",
            "base_url": "https://brabble.ai",
            "api_url": settings.brabble_api_url,
            "is_enabled": bool(settings.brabble_api_key),
            "requires_api_key": True,
            "rate_limit_info": "1,000 requests/day free tier (midnight IST reset)",
            "attribution_text": "Powered by Brabble.ai Listings API when BRABBLE_API_KEY is set.",
        },
        {
            "key": "manual",
            "name": "Student & Admin Submissions",
            "base_url": "http://localhost:3000/inbox",
            "api_url": None,
            "is_enabled": True,
            "requires_api_key": False,
            "rate_limit_info": "User-submitted links reviewed by Admin",
            "attribution_text": "Submitted manually by students or admins and reviewed in queue.",
        },
    ]

    source_map: dict[str, OpportunitySource] = {}
    for spec in sources_spec:
        src = db.scalar(select(OpportunitySource).where(OpportunitySource.key == spec["key"]))
        if not src:
            src = OpportunitySource(**spec)
            db.add(src)
            db.flush()
        else:
            src.api_url = spec["api_url"]
            src.is_enabled = spec["is_enabled"]
        source_map[spec["key"]] = src
    counts["sources"] = len(source_map)

    # 4. Clearly labelled fictional sample opportunities covering ALL categories & edge cases
    sample_specs = [
        {
            "slug": "sample-kaveri-civic-ai-hackathon",
            "title": "Sample Kaveri Civic AI Hackathon",
            "summary": (
                "Illustrative 36-hour Bengaluru in-person hackathon focused on transit, "
                "water resilience, and civic automation for engineering students."
            ),
            "description": (
                "Fictional sample listing demonstrating an Indian in-person hackathon with "
                "explicit city/state eligibility, team-size rules (2-4), and free entry. "
                "Organised by Kaveri Civic Tech Collective (fictional sample organiser)."
            ),
            "category": "hackathon",
            "organiser": "Kaveri Civic Tech Collective (Sample)",
            "organiser_type": "community",
            "mode": "in_person",
            "country": "India",
            "country_code": "IN",
            "state": "Karnataka",
            "city": "Bengaluru",
            "venue": "Sample Innovation Campus, Indiranagar",
            "application_deadline_at": now + timedelta(days=4),
            "event_start_at": now + timedelta(days=11),
            "event_end_at": now + timedelta(days=13),
            "timezone": "Asia/Kolkata",
            "is_date_only": False,
            "is_free": True,
            "prize_text": "₹1,50,000 sample prize pool",
            "prize_inr": 150000,
            "team_size_min": 2,
            "team_size_max": 4,
            "beginner_friendly": True,
            "preparation_effort_hours": 10,
            "official_source_url": "https://example.invalid/samples/kaveri-civic-ai",
            "registration_url": "https://example.invalid/samples/kaveri-civic-ai/register",
            "tags": ["ai", "backend", "climate", "civic-tech"],
            "skills": [("Python", "required"), ("FastAPI", "required"), ("React", "desirable")],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "eligible_states": ["Karnataka"],
                "eligible_cities": ["Bengaluru"],
                "allowed_degrees": ["B.Tech", "B.E."],
                "min_academic_year": 1,
                "max_academic_year": 4,
                "student_only": True,
                "team_required": True,
                "source_eligibility_text": (
                    "Open to B.Tech/B.E. students residing in Bengaluru, Karnataka. Teams of 2-4."
                ),
            },
        },
        {
            "slug": "sample-northstar-global-online-buildathon",
            "title": "Sample Northstar Global Agentic Systems Buildathon",
            "summary": (
                "Illustrative online buildathon exploring open developer tools. "
                "Country eligibility is deliberately unspecified by source."
            ),
            "description": (
                "Fictional sample listing exercising an online international-style hackathon "
                "where the upstream listing did not publish eligible countries. OpportunityOS "
                "therefore marks eligibility as 'uncertain' instead of assuming worldwide access."
            ),
            "category": "hackathon",
            "organiser": "Northstar Open Lab (Sample)",
            "organiser_type": "nonprofit",
            "mode": "online",
            "country": None,
            "country_code": None,
            "state": None,
            "city": None,
            "application_deadline_at": now + timedelta(days=9),
            "event_start_at": now + timedelta(days=16),
            "event_end_at": now + timedelta(days=18),
            "timezone": "UTC",
            "is_date_only": False,
            "is_free": True,
            "prize_text": "$5,000 illustrative grants",
            "team_size_min": 1,
            "team_size_max": 4,
            "beginner_friendly": False,
            "preparation_effort_hours": 14,
            "official_source_url": "https://example.invalid/samples/northstar-buildathon",
            "registration_url": "https://example.invalid/samples/northstar-buildathon/apply",
            "tags": ["ai", "open_source", "agents", "developer-tools"],
            "skills": [
                ("Python", "required"),
                ("Generative AI", "required"),
                ("Docker", "desirable"),
            ],
            "req": {
                "open_to_all_countries": None,  # Unknown! Must become 'uncertain'
                "eligible_countries": None,
                "student_only": True,
                "team_required": False,
                "source_eligibility_text": (
                    "Online global event for builders. Eligible jurisdictions not listed."
                ),
            },
        },
        {
            "slug": "sample-deccan-hybrid-mobility-hack",
            "title": "Sample Deccan Hybrid Smart Mobility Hackathon",
            "summary": (
                "Illustrative hybrid hackathon (online qualifier + Pune/Bengaluru showcase) "
                "with missing age/year bounds on listing."
            ),
            "description": (
                "Fictional sample listing demonstrating hybrid mode and missing explicit age/year "
                "bounds while stating India student eligibility."
            ),
            "category": "hackathon",
            "organiser": "Deccan Mobility Guild (Sample)",
            "organiser_type": "company",
            "mode": "hybrid",
            "country": "India",
            "country_code": "IN",
            "state": "Maharashtra",
            "city": "Pune",
            "application_deadline_at": now + timedelta(days=14),
            "event_start_at": now + timedelta(days=25),
            "event_end_at": now + timedelta(days=27),
            "timezone": None,
            "is_date_only": True,
            "temporal_precision": {"start": "date", "end": "date", "timezone": None},
            "is_free": True,
            "prize_text": "₹2,00,000 sample hardware credits",
            "prize_inr": 200000,
            "team_size_min": 2,
            "team_size_max": 5,
            "beginner_friendly": True,
            "preparation_effort_hours": 8,
            "official_source_url": "https://example.invalid/samples/deccan-mobility",
            "registration_url": "https://example.invalid/samples/deccan-mobility/join",
            "tags": ["robotics", "hardware", "climate", "backend"],
            "skills": [
                ("Python", "required"),
                ("Embedded Systems", "desirable"),
                ("ROS2 / Robotics", "desirable"),
            ],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "student_only": True,
                "team_required": True,
                "source_eligibility_text": (
                    "Indian university teams of 2-5. Date-only schedule; timezone unconfirmed."
                ),
            },
        },
        {
            "slug": "sample-young-builders-age-gated-sprint",
            "title": "Sample Horizon Under-22 Campus Sprint",
            "summary": (
                "Illustrative hackathon with an explicit age limit (max 22) and nationality "
                "requirement to test missing optional profile fields."
            ),
            "description": (
                "Fictional sample listing requiring age <= 22. If your profile age is blank, "
                "eligibility stays 'uncertain' until you choose to add your age."
            ),
            "category": "hackathon",
            "organiser": "Horizon Student Foundation (Sample)",
            "organiser_type": "student_club",
            "mode": "online",
            "country": "India",
            "country_code": "IN",
            "application_deadline_at": now + timedelta(days=18),
            "event_start_at": now + timedelta(days=28),
            "event_end_at": now + timedelta(days=30),
            "timezone": "Asia/Kolkata",
            "is_date_only": False,
            "is_free": True,
            "prize_text": "₹75,000 sample awards",
            "prize_inr": 75000,
            "team_size_min": 1,
            "team_size_max": 3,
            "beginner_friendly": True,
            "preparation_effort_hours": 6,
            "official_source_url": "https://example.invalid/samples/horizon-u22",
            "registration_url": "https://example.invalid/samples/horizon-u22/register",
            "tags": ["web", "ai", "beginner"],
            "skills": [("TypeScript", "required"), ("React", "required")],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "max_age": 22,
                "student_only": True,
                "source_eligibility_text": "Indian engineering students aged 22 or younger.",
            },
        },
        {
            "slug": "sample-expired-monsoon-codefest",
            "title": "Sample Monsoon Codefest 2026 (Closed)",
            "summary": (
                "Illustrative expired hackathon included to verify closed events are clearly "
                "labelled expired and never surfaced as open."
            ),
            "description": (
                "Fictional past event whose application deadline and event window have already "
                "closed. Used to verify expired badges and filtering."
            ),
            "category": "hackathon",
            "organiser": "Monsoon Developers Guild (Sample)",
            "organiser_type": "community",
            "mode": "online",
            "country": "India",
            "country_code": "IN",
            "application_deadline_at": now - timedelta(days=14),
            "event_start_at": now - timedelta(days=10),
            "event_end_at": now - timedelta(days=8),
            "timezone": "Asia/Kolkata",
            "is_date_only": False,
            "is_free": True,
            "verification_status": "expired",
            "official_source_url": "https://example.invalid/samples/monsoon-codefest",
            "registration_url": "https://example.invalid/samples/monsoon-codefest",
            "tags": ["backend", "open_source"],
            "skills": [("Python", "required")],
            "req": {
                "open_to_all_countries": True,
                "student_only": True,
                "source_eligibility_text": "Closed sample listing.",
            },
        },
        {
            "slug": "sample-bengaluru-paid-systems-bootcamp",
            "title": "Sample High-Throughput Systems Workshop & Conf",
            "summary": (
                "Illustrative paid weekend systems engineering conference in Bengaluru with "
                "student discount pass."
            ),
            "description": (
                "Fictional paid workshop/conference listing demonstrating paid fee transparency "
                "and branch-specific engineering alignment."
            ),
            "category": "conference",
            "organiser": "Banyan Systems Forum (Sample)",
            "organiser_type": "community",
            "mode": "in_person",
            "country": "India",
            "country_code": "IN",
            "state": "Karnataka",
            "city": "Bengaluru",
            "application_deadline_at": now + timedelta(days=20),
            "event_start_at": now + timedelta(days=32),
            "event_end_at": now + timedelta(days=33),
            "timezone": "Asia/Kolkata",
            "is_date_only": False,
            "is_free": False,
            "fee_amount": "₹799 student pass (sample)",
            "beginner_friendly": False,
            "preparation_effort_hours": 4,
            "official_source_url": "https://example.invalid/samples/banyan-systems-conf",
            "registration_url": "https://example.invalid/samples/banyan-systems-conf/tickets",
            "tags": ["systems", "rust", "go", "backend"],
            "skills": [("Rust", "desirable"), ("Go", "desirable"), ("Docker", "required")],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "eligible_states": ["Karnataka"],
                "eligible_cities": ["Bengaluru"],
                "allowed_branches": ["CSE", "IT", "AI/DS", "ECE"],
                "student_only": True,
                "source_eligibility_text": "Open to CSE/IT/AI-DS/ECE students in Bengaluru.",
            },
        },
        {
            "slug": "sample-vayu-paid-fee-unknown-bootcamp",
            "title": "Sample Applied Embedded Firmware Bootcamp",
            "summary": (
                "Illustrative paid bootcamp where the source marks entry as non-free without "
                "listing an exact ticket amount."
            ),
            "description": (
                "Fictional sample record testing is_free=False with fee_amount=None."
            ),
            "category": "workshop",
            "organiser": "Vayu Electronics Collective (Sample)",
            "organiser_type": "company",
            "mode": "hybrid",
            "country": "India",
            "country_code": "IN",
            "state": "Tamil Nadu",
            "city": "Chennai",
            "application_deadline_at": now + timedelta(days=11),
            "event_start_at": now + timedelta(days=22),
            "event_end_at": None,
            "timezone": None,
            "is_date_only": True,
            "is_free": False,
            "fee_amount": None,
            "beginner_friendly": True,
            "preparation_effort_hours": 5,
            "official_source_url": "https://example.invalid/samples/vayu-firmware",
            "registration_url": "https://example.invalid/samples/vayu-firmware/enroll",
            "tags": ["hardware", "embedded", "iot"],
            "skills": [("Embedded Systems", "required")],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "allowed_branches": ["ECE", "EE", "Instrumentation", "CSE"],
                "student_only": True,
                "source_eligibility_text": "Paid registration (exact fee not published).",
            },
        },
        {
            "slug": "sample-sahayadri-backend-internship",
            "title": "Sample Sahyadri Cloud Telemetry Summer Internship",
            "summary": (
                "Illustrative 8-week remote software engineering internship for 3rd-year India "
                "undergraduates with monthly stipend."
            ),
            "description": (
                "Fictional internship opportunity demonstrating stipend metadata, academic year "
                "constraints (Year 3–4), and skill-gap roadmap integration."
            ),
            "category": "internship",
            "organiser": "Sahyadri Telemetry Labs (Sample)",
            "organiser_type": "company",
            "mode": "online",
            "country": "India",
            "country_code": "IN",
            "application_deadline_at": now + timedelta(days=15),
            "event_start_at": now + timedelta(days=45),
            "event_end_at": now + timedelta(days=100),
            "timezone": "Asia/Kolkata",
            "is_date_only": True,
            "is_free": True,
            "stipend_text": "₹25,000 / month (sample)",
            "stipend_inr": 25000,
            "beginner_friendly": False,
            "preparation_effort_hours": 16,
            "official_source_url": "https://example.invalid/samples/sahyadri-internship",
            "registration_url": "https://example.invalid/samples/sahyadri-internship/apply",
            "tags": ["backend", "cloud", "python", "data"],
            "skills": [
                ("Python", "required"),
                ("FastAPI", "required"),
                ("PostgreSQL", "required"),
                ("Docker", "desirable"),
            ],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "allowed_branches": ["CSE", "IT", "AI/DS", "ECE"],
                "min_academic_year": 3,
                "max_academic_year": 4,
                "student_only": True,
                "source_eligibility_text": "Open to Year 3-4 CSE/IT/AI-DS/ECE students in India.",
            },
        },
        {
            "slug": "sample-quantforge-coding-contest",
            "title": "Sample QuantForge Algorithmic & Data Challenge",
            "summary": (
                "Illustrative 4-hour competitive programming & ML ranking contest open across "
                "Indian engineering campuses."
            ),
            "description": "Fictional competitive coding & data science competition.",
            "category": "competition",
            "organiser": "QuantForge Campus League (Sample)",
            "organiser_type": "company",
            "mode": "online",
            "country": "India",
            "country_code": "IN",
            "application_deadline_at": now + timedelta(days=6),
            "event_start_at": now + timedelta(days=8),
            "event_end_at": now + timedelta(days=8, hours=4),
            "timezone": "Asia/Kolkata",
            "is_date_only": False,
            "is_free": True,
            "prize_text": "₹1,00,000 sample prizes",
            "prize_inr": 100000,
            "beginner_friendly": False,
            "preparation_effort_hours": 6,
            "official_source_url": "https://example.invalid/samples/quantforge",
            "registration_url": "https://example.invalid/samples/quantforge/compete",
            "tags": ["algorithms", "data", "ml"],
            "skills": [("Python", "required"), ("Data Analysis", "required")],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "student_only": True,
                "source_eligibility_text": "Indian college students.",
            },
        },
        {
            "slug": "sample-indus-undergrad-research-programme",
            "title": "Sample Indus Undergraduate ML Systems Research Track",
            "summary": (
                "Illustrative 10-week mentored research fellowship on efficient inference for "
                "engineering undergraduates."
            ),
            "description": "Fictional undergraduate research programme listing.",
            "category": "research",
            "organiser": "Indus Institute Research Wing (Sample)",
            "organiser_type": "university",
            "mode": "hybrid",
            "country": "India",
            "country_code": "IN",
            "state": "Karnataka",
            "city": "Bengaluru",
            "application_deadline_at": now + timedelta(days=24),
            "event_start_at": now + timedelta(days=50),
            "event_end_at": now + timedelta(days=120),
            "timezone": None,
            "is_date_only": True,
            "is_free": True,
            "stipend_text": "₹18,000 / month fellowship (sample)",
            "stipend_inr": 18000,
            "beginner_friendly": False,
            "preparation_effort_hours": 18,
            "official_source_url": "https://example.invalid/samples/indus-research",
            "registration_url": "https://example.invalid/samples/indus-research/apply",
            "tags": ["ai", "research", "systems"],
            "skills": [("Python", "required"), ("Machine Learning", "required")],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "min_academic_year": 2,
                "max_academic_year": 4,
                "student_only": True,
                "source_eligibility_text": "Year 2-4 engineering undergrads in India.",
            },
        },
        {
            "slug": "sample-tara-open-source-fellowship",
            "title": "Sample Tara Open-Source Contributor Fellowship",
            "summary": (
                "Illustrative 12-week remote open-source engineering mentorship cohort for "
                "first-time student contributors."
            ),
            "description": "Fictional open-source programme & fellowship sample.",
            "category": "open_source",
            "organiser": "Tara OSS Commons (Sample)",
            "organiser_type": "nonprofit",
            "mode": "online",
            "country": None,
            "country_code": None,
            "application_deadline_at": now + timedelta(days=21),
            "event_start_at": now + timedelta(days=38),
            "event_end_at": now + timedelta(days=122),
            "timezone": "UTC",
            "is_date_only": True,
            "is_free": True,
            "stipend_text": "$1,500 illustrative stipend",
            "beginner_friendly": True,
            "preparation_effort_hours": 12,
            "official_source_url": "https://example.invalid/samples/tara-oss",
            "registration_url": "https://example.invalid/samples/tara-oss/apply",
            "tags": ["open_source", "backend", "web"],
            "skills": [
                ("Python", "required"),
                ("TypeScript", "desirable"),
                ("Docker", "desirable"),
            ],
            "req": {
                "open_to_all_countries": True,
                "student_only": True,
                "source_eligibility_text": "Explicitly open to university students worldwide.",
            },
        },
        {
            "slug": "sample-aravalli-climate-fellowship",
            "title": "Sample Aravalli Student Climate Builders Fellowship",
            "summary": (
                "Illustrative semester-long fellowship pairing engineering undergrads with civic "
                "sustainability mentors."
            ),
            "description": "Fictional student fellowship sample.",
            "category": "fellowship",
            "organiser": "Aravalli Civic Fellowship (Sample)",
            "organiser_type": "nonprofit",
            "mode": "online",
            "country": "India",
            "country_code": "IN",
            "application_deadline_at": now + timedelta(days=27),
            "event_start_at": now + timedelta(days=40),
            "event_end_at": None,
            "timezone": "Asia/Kolkata",
            "is_date_only": True,
            "is_free": True,
            "beginner_friendly": True,
            "preparation_effort_hours": 8,
            "official_source_url": "https://example.invalid/samples/aravalli-fellowship",
            "registration_url": "https://example.invalid/samples/aravalli-fellowship/apply",
            "tags": ["climate", "product", "ai"],
            "skills": [("Data Analysis", "desirable"), ("Python", "desirable")],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "student_only": True,
                "source_eligibility_text": "Open to all Indian undergraduate branches.",
            },
        },
        {
            "slug": "sample-merit-stem-travel-scholarship",
            "title": "Sample Meridian Student Developer Conference Grant",
            "summary": (
                "Illustrative micro-grant covering domestic travel and registration for "
                "undergraduate conference speakers and builders."
            ),
            "description": "Fictional scholarship and grant sample.",
            "category": "scholarship",
            "organiser": "Meridian Education Trust (Sample)",
            "organiser_type": "nonprofit",
            "mode": "online",
            "country": "India",
            "country_code": "IN",
            "application_deadline_at": now + timedelta(days=19),
            "event_start_at": None,
            "event_end_at": None,
            "timezone": "Asia/Kolkata",
            "is_date_only": True,
            "is_free": True,
            "prize_text": "Up to ₹20,000 travel grant (sample)",
            "prize_inr": 20000,
            "beginner_friendly": True,
            "preparation_effort_hours": 3,
            "official_source_url": "https://example.invalid/samples/meridian-grant",
            "registration_url": "https://example.invalid/samples/meridian-grant/apply",
            "tags": ["scholarship", "open_source", "conference"],
            "skills": [],
            "req": {
                "open_to_all_countries": False,
                "eligible_countries": ["India"],
                "required_nationalities": ["Indian"],
                "student_only": True,
                "source_eligibility_text": (
                    "Requires Indian nationality and enrolled undergraduate status."
                ),
            },
        },
        {
            "slug": "sample-campus-oss-maintainer-office-hours",
            "title": "Sample Campus Open-Source Maintainer Clinic",
            "summary": (
                "Illustrative community mentoring session helping engineering students turn class "
                "projects into maintainable open-source tools."
            ),
            "description": "Fictional 'other' category student opportunity.",
            "category": "other",
            "organiser": "South Asia Student Dev Network (Sample)",
            "organiser_type": "community",
            "mode": "online",
            "country": None,
            "country_code": None,
            "application_deadline_at": now + timedelta(days=7),
            "event_start_at": now + timedelta(days=12),
            "event_end_at": now + timedelta(days=12, hours=2),
            "timezone": "Asia/Kolkata",
            "is_date_only": False,
            "is_free": True,
            "beginner_friendly": True,
            "preparation_effort_hours": 2,
            "official_source_url": "https://example.invalid/samples/oss-clinic",
            "registration_url": "https://example.invalid/samples/oss-clinic/rsvp",
            "tags": ["open_source", "mentorship", "beginner"],
            "skills": [("Python", "desirable")],
            "req": {
                "open_to_all_countries": True,
                "student_only": True,
                "source_eligibility_text": "Open online to undergraduate students.",
            },
        },
    ]

    opp_map: dict[str, Opportunity] = {}
    sample_src = source_map["sample"]
    for spec in sample_specs:
        existing_opp = db.scalar(select(Opportunity).where(Opportunity.slug == spec["slug"]))
        if existing_opp:
            opp_map[spec["slug"]] = existing_opp
            continue

        raw_hash = hashlib.sha256(
            json.dumps(spec, default=str, sort_keys=True).encode("utf-8")
        ).hexdigest()
        opp = Opportunity(
            title=spec["title"],
            slug=spec["slug"],
            summary=spec["summary"],
            description=spec["description"],
            category=spec["category"],
            organiser=spec["organiser"],
            organiser_type=spec.get("organiser_type"),
            mode=spec["mode"],
            country=spec.get("country"),
            country_code=spec.get("country_code"),
            state=spec.get("state"),
            city=spec.get("city"),
            venue=spec.get("venue"),
            application_deadline_at=spec.get("application_deadline_at"),
            event_start_at=spec.get("event_start_at"),
            event_end_at=spec.get("event_end_at"),
            timezone=spec.get("timezone"),
            is_date_only=spec.get("is_date_only", False),
            temporal_precision=spec.get("temporal_precision"),
            is_free=spec.get("is_free"),
            fee_amount=spec.get("fee_amount"),
            stipend_text=spec.get("stipend_text"),
            stipend_inr=spec.get("stipend_inr"),
            prize_text=spec.get("prize_text"),
            prize_inr=spec.get("prize_inr"),
            team_size_min=spec.get("team_size_min"),
            team_size_max=spec.get("team_size_max"),
            beginner_friendly=spec.get("beginner_friendly"),
            preparation_effort_hours=spec.get("preparation_effort_hours"),
            official_source_url=spec["official_source_url"],
            registration_url=spec["registration_url"],
            source_platform="Sample Seed",
            source_id=sample_src.id,
            raw_record_hash=raw_hash,
            dedup_fingerprint=raw_hash[:32],
            is_demo_data=True,
            is_picked=spec["slug"] == "sample-kaveri-civic-ai-hackathon",
            verification_status=spec.get("verification_status", "sample"),
            last_checked_at=now,
        )
        db.add(opp)
        db.flush()

        for tag in spec.get("tags", []):
            db.add(OpportunityTag(opportunity_id=opp.id, tag=tag))

        req_data = spec.get("req", {})
        db.add(OpportunityRequirement(opportunity_id=opp.id, **req_data))

        for s_name, req_level in spec.get("skills", []):
            sk = _get_or_create_skill(db, s_name)
            db.add(
                OpportunitySkill(
                    opportunity_id=opp.id, skill_id=sk.id, requirement_level=req_level
                )
            )

        opp_map[spec["slug"]] = opp
        counts["opportunities"] += 1

    # 5. Seed demo student productivity data (idempotent checks)
    kaveri = opp_map["sample-kaveri-civic-ai-hackathon"]
    sahyadri = opp_map["sample-sahayadri-backend-internship"]

    if not db.scalar(select(SavedOpportunity).where(SavedOpportunity.user_id == student.id)):
        db.add(SavedOpportunity(user_id=student.id, opportunity_id=kaveri.id))
        db.add(SavedOpportunity(user_id=student.id, opportunity_id=sahyadri.id))

    if not db.scalar(select(Application).where(Application.user_id == student.id)):
        app_1 = Application(
            user_id=student.id,
            opportunity_id=kaveri.id,
            status="preparing",
            notes=(
                "Team formed with Priya (ML) & Rohan (Hardware/Systems). "
                "Need civic dataset pitch."
            ),
            next_action="Submit architecture abstract before Friday 8 PM IST",
            next_action_due_at=now + timedelta(days=3),
            external_link=kaveri.registration_url,
        )
        app_2 = Application(
            user_id=student.id,
            opportunity_id=sahyadri.id,
            status="interested",
            notes="Need to strengthen Docker & FastAPI async tests before applying.",
            next_action="Polish GitHub telemetry repo README",
            next_action_due_at=now + timedelta(days=6),
            external_link=sahyadri.registration_url,
        )
        db.add_all([app_1, app_2])
        db.flush()

        # Team
        team = Team(
            owner_user_id=student.id,
            opportunity_id=kaveri.id,
            name="Kaveri Civic Builders",
            description="Sample hackathon squad building transit & water outage alerts.",
            looking_for_roles=["UI Designer"],
        )
        db.add(team)
        db.flush()
        db.add_all(
            [
                TeamMember(
                    team_id=team.id,
                    user_id=student.id,
                    display_name=student.full_name,
                    role="leader",
                    invite_status="active",
                    notes="FastAPI & backend lead",
                ),
                TeamMember(
                    team_id=team.id,
                    user_id=teammate_1.id,
                    display_name=teammate_1.full_name,
                    role="ml",
                    invite_status="active",
                    notes="Data & forecasting",
                ),
            ]
        )

        # Tasks + subtasks
        t1 = Task(
            user_id=student.id,
            opportunity_id=kaveri.id,
            application_id=app_1.id,
            team_id=team.id,
            title="Draft problem statement & API contract for Kaveri Civic AI",
            description="Outline 36-hour MVP scope and civic dataset schema.",
            category="prep",
            priority="high",
            status="in_progress",
            due_at=now + timedelta(days=2),
            estimated_minutes=90,
        )
        t2 = Task(
            user_id=student.id,
            opportunity_id=sahyadri.id,
            application_id=app_2.id,
            title="Complete Docker Compose lab for Sahyadri Internship prep",
            category="learning",
            priority="medium",
            status="todo",
            due_at=now + timedelta(days=5),
            estimated_minutes=120,
        )
        db.add_all([t1, t2])
        db.flush()
        db.add_all(
            [
                TaskSubtask(
                    task_id=t1.id,
                    title="Select Bengaluru GTFS / civic water dataset",
                    is_completed=True,
                    position=0,
                ),
                TaskSubtask(
                    task_id=t1.id,
                    title="Sketch FastAPI endpoint schema",
                    is_completed=False,
                    position=1,
                ),
            ]
        )

        # Calendar events
        db.add_all(
            [
                CalendarEvent(
                    user_id=student.id,
                    opportunity_id=kaveri.id,
                    title="Deadline: Sample Kaveri Civic AI Hackathon",
                    event_type="deadline",
                    start_at=kaveri.application_deadline_at or (now + timedelta(days=4)),
                    timezone="Asia/Kolkata",
                    is_date_only=False,
                ),
                CalendarEvent(
                    user_id=student.id,
                    task_id=t1.id,
                    title="Prep Block: Draft Kaveri Civic AI Architecture",
                    event_type="prep_block",
                    start_at=now + timedelta(days=1, hours=2),
                    end_at=now + timedelta(days=1, hours=4),
                    timezone="Asia/Kolkata",
                    is_date_only=False,
                ),
            ]
        )

    if not db.scalar(select(InboxItem).where(InboxItem.user_id == student.id)):
        db.add(
            InboxItem(
                user_id=student.id,
                title="Department notice: Embedded Systems Workshop next Saturday",
                source_type="manual_paste",
                source_label="College Notice Paste",
                raw_content=(
                    "Dept of CSE & ECE invites 2nd and 3rd year students for a hands-on "
                    "Edge AI Workshop next Saturday 10:00 AM - 4:00 PM at Block B Seminar Hall. "
                    "Registration closes 3 days before."
                ),
                extracted_payload={
                    "suggested_title": "Edge AI Hands-on Campus Workshop",
                    "category": "workshop",
                    "mode": "in_person",
                    "deadline_hint": "3 days before Saturday",
                },
                status="unread",
            )
        )

    if not db.scalar(select(LearningRoadmap).where(LearningRoadmap.user_id == student.id)):
        rm = LearningRoadmap(
            user_id=student.id,
            opportunity_id=sahyadri.id,
            title="7-Day Prep: Sample Sahyadri Cloud Telemetry Internship",
            template_days=7,
            goal_summary="Close Docker & async FastAPI testing gaps before submitting application.",
            known_skill_gaps=["Docker (not yet in your profile)"],
            unknown_skill_checks=["Verify PostgreSQL indexing confidence"],
            milestones=[
                {
                    "id": "m1",
                    "day_label": "Day 1–2",
                    "title": "Containerize FastAPI + Postgres locally",
                    "estimated_hours": 3,
                    "completed": True,
                },
                {
                    "id": "m2",
                    "day_label": "Day 3–5",
                    "title": "Write integration tests and telemetry metrics endpoint",
                    "estimated_hours": 4,
                    "completed": False,
                },
                {
                    "id": "m3",
                    "day_label": "Day 6–7",
                    "title": "Finalize portfolio README & submit application",
                    "estimated_hours": 2,
                    "completed": False,
                },
            ],
            ai_generated=False,
        )
        db.add(rm)
        db.flush()
        db.add_all(
            [
                LearningResource(
                    roadmap_id=rm.id,
                    title="FastAPI Official Tutorial & Testing Docs",
                    url="https://fastapi.tiangolo.com/tutorial/",
                    resource_type="docs",
                    is_completed=True,
                    is_grounded=True,
                ),
                LearningResource(
                    roadmap_id=rm.id,
                    title="Docker Compose Official Getting Started Guide",
                    url="https://docs.docker.com/compose/gettingstarted/",
                    resource_type="docs",
                    is_completed=False,
                    is_grounded=True,
                ),
            ]
        )

    if not db.scalar(select(Achievement).where(Achievement.user_id == student.id)):
        db.add(
            Achievement(
                user_id=student.id,
                title="Campus Open-Source Sprint Finalist (Sample Entry)",
                issuer="Bengaluru Engineering Club (Sample)",
                category="finalist",
                achieved_on=date(2026, 9, 18),
                description="Built a student timetable parser in Python and FastAPI.",
                is_self_reported=True,
            )
        )

    if not db.scalar(select(Notification).where(Notification.user_id == student.id)):
        db.add_all(
            [
                Notification(
                    user_id=student.id,
                    category="deadline",
                    title="Deadline approaching: Sample Kaveri Civic AI Hackathon",
                    body="Applications close in 4 days. Review your architecture abstract task.",
                    link_url=f"/opportunities/{kaveri.id}",
                    dedup_key=f"seed-deadline-{kaveri.slug}",
                    is_read=False,
                    delivered_channels=["in_app"],
                ),
                Notification(
                    user_id=student.id,
                    category="system",
                    title="Sample catalogue loaded",
                    body=(
                        "Sample listings are clearly marked 'Sample listing'. Connect Hackalendar "
                        "or Brabble in Admin Sources to ingest live events."
                    ),
                    link_url="/discover",
                    dedup_key="seed-welcome-sample",
                    is_read=False,
                    delivered_channels=["in_app"],
                ),
            ]
        )

    db.commit()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed local OpportunityOS database")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop and recreate all tables in local development DB before seeding",
    )
    args = parser.parse_args()

    if args.reset:
        settings = get_settings()
        if settings.app_env == "production":
            raise RuntimeError("Refusing to reset database when APP_ENV=production")
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        counts = seed_database(db)
        print(f"Seed complete: {counts}")


if __name__ == "__main__":
    main()

"""Auth, profile isolation, seed idempotency, and deterministic eligibility tests."""

import os
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.models.entities import Opportunity, OpportunityRequirement, StudentProfile, UserPreference
from app.seed import seed_database
from app.services.eligibility_service import evaluate_opportunity_for_student


@pytest.fixture()
def test_db_session(tmp_path):
    db_file = tmp_path / "test_opp.db"
    engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}, future=True
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestingSession() as db:
        seed_database(db)
        yield db
    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)


def test_register_login_and_profile_isolation(test_db_session):
    client = TestClient(app)

    # Register new student
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newstudent@example.edu",
            "password": "StrongPassword!123",
            "full_name": "Meera Iyer",
        },
    )
    assert r.status_code == 201
    assert r.json()["email"] == "newstudent@example.edu"
    assert r.json()["role"] == "student"

    # Profile requires cookie and returns isolated data
    me = client.get("/api/v1/profiles/me")
    assert me.status_code == 200
    assert me.json()["email"] == "newstudent@example.edu"

    # Update profile progressively
    patched = client.patch(
        "/api/v1/profiles/me",
        json={"branch": "ECE", "city": "Chennai", "state": "Tamil Nadu", "academic_year": 2},
    )
    assert patched.status_code == 200
    assert patched.json()["profile"]["branch"] == "ECE"

    # Logout clears session
    client.post("/api/v1/auth/logout")
    unauth = client.get("/api/v1/profiles/me")
    assert unauth.status_code == 401


def test_seed_is_idempotent(test_db_session):
    counts_second = seed_database(test_db_session)
    assert counts_second["opportunities"] == 0


def test_eligibility_never_turns_unknown_into_eligible():
    now = datetime.now(UTC)
    profile = StudentProfile(country="India", state="Karnataka", city="Bengaluru", branch="CSE")
    prefs = UserPreference(preferred_categories=["hackathon"], preferred_modes=["online"])

    opp = Opportunity(
        title="Global Unknown Country Hack",
        slug="global-unknown",
        summary="Test",
        description="Test",
        category="hackathon",
        organiser="Test Org",
        mode="online",
        application_deadline_at=now + timedelta(days=5),
        source_platform="Test",
        is_demo_data=True,
        verification_status="sample",
    )
    opp.requirements = OpportunityRequirement(
        open_to_all_countries=None,
        eligible_countries=[],
        student_only=True,
    )

    report = evaluate_opportunity_for_student(opp, profile, prefs, now=now)
    assert report.status == "uncertain"
    assert any("country" in reason.lower() for reason in report.unknown_reasons)


def test_eligibility_city_restriction_and_age_unknown():
    now = datetime.now(UTC)
    opp = Opportunity(
        title="Bengaluru In-Person Hack",
        slug="blr-hack",
        summary="Test",
        description="Test",
        category="hackathon",
        organiser="Test Org",
        mode="in_person",
        country="India",
        state="Karnataka",
        city="Bengaluru",
        application_deadline_at=now + timedelta(days=5),
        source_platform="Test",
        is_demo_data=True,
        verification_status="sample",
    )
    opp.requirements = OpportunityRequirement(
        open_to_all_countries=False,
        eligible_countries=["India"],
        eligible_states=["Karnataka"],
        eligible_cities=["Bengaluru"],
        max_age=22,
        student_only=True,
    )

    # Blank age -> uncertain
    p_no_age = StudentProfile(
        country="India", state="Karnataka", city="Bengaluru", branch="CSE", age=None
    )
    r1 = evaluate_opportunity_for_student(opp, p_no_age, None, now=now)
    assert r1.status == "uncertain"
    assert "age" in r1.missing_profile_fields

    # Wrong city -> not_eligible
    p_pune = StudentProfile(
        country="India", state="Maharashtra", city="Pune", branch="CSE", age=20
    )
    r2 = evaluate_opportunity_for_student(opp, p_pune, None, now=now)
    assert r2.status == "not_eligible"

    # Matching city + age + degree -> eligible
    p_blr = StudentProfile(
        country="India",
        state="Karnataka",
        city="Bengaluru",
        branch="CSE",
        degree="B.Tech",
        age=20,
    )
    r3 = evaluate_opportunity_for_student(opp, p_blr, None, now=now)
    assert r3.status == "eligible"

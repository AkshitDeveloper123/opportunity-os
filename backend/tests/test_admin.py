"""Phase 8 admin RBAC, review queue, duplicate merge, and integration status tests."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app
from app.seed import seed_database


@pytest.fixture()
def admin_env(tmp_path):
    db_file = tmp_path / "test_admin.db"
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

    yield TestClient(app)

    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)


def test_student_cannot_access_admin_endpoints(admin_env):
    client = admin_env
    settings = get_settings()

    client.post(
        "/api/v1/auth/login",
        json={
            "email": "student@opportunityos.local",
            "password": settings.demo_student_password,
        },
    )
    assert client.get("/api/v1/admin/overview").status_code == 403
    assert client.get("/api/v1/admin/review").status_code == 403
    assert (
        client.post(
            "/api/v1/admin/review/00000000-0000-0000-0000-000000000000",
            json={"action": "approve"},
        ).status_code
        == 403
    )

    # Integrations settings accessible to student without leaking secrets
    integ = client.get("/api/v1/settings/integrations")
    assert integ.status_code == 200
    assert any(i["key"] == "whatsapp" for i in integ.json()["integrations"])


def test_admin_can_review_approve_expire_and_merge(admin_env):
    client = admin_env
    settings = get_settings()

    # Student submits a pending listing
    client.post(
        "/api/v1/auth/login",
        json={
            "email": "student@opportunityos.local",
            "password": settings.demo_student_password,
        },
    )
    sub = client.post(
        "/api/v1/opportunities/submit",
        json={
            "title": "Student Submitted Hackathon",
            "summary": "Public student robotics hackathon submission",
            "category": "hackathon",
            "organiser": "Campus Robotics Club",
            "mode": "online",
            "official_source_url": "https://example.org/robotics-hack",
        },
    )
    assert sub.status_code == 201
    opp_id = sub.json()["id"]
    assert sub.json()["verification_status"] == "pending_review"

    # Admin logs in and reviews
    client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@opportunityos.local",
            "password": settings.demo_admin_password,
        },
    )
    overview = client.get("/api/v1/admin/overview")
    assert overview.status_code == 200
    assert overview.json()["counts"]["pending_review"] >= 1

    approved = client.post(
        f"/api/v1/admin/review/{opp_id}",
        json={"action": "approve", "review_notes": "Verified URL"},
    )
    assert approved.status_code == 200
    assert approved.json()["verification_status"] == "verified"

    expired = client.post(
        f"/api/v1/admin/review/{opp_id}",
        json={"action": "expire"},
    )
    assert expired.status_code == 200
    assert expired.json()["verification_status"] == "expired"

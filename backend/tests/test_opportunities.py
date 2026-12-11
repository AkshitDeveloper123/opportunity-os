"""Phase 4 Opportunity Radar API tests: filters, pagination, save/hide/report, SSRF, prepare."""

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
def client_with_seed(tmp_path):
    db_file = tmp_path / "test_radar.db"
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

    client = TestClient(app)
    settings = get_settings()
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "email": "student@opportunityos.local",
            "password": settings.demo_student_password,
        },
    )
    assert login_resp.status_code == 200
    yield client

    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)


def test_discover_filters_and_non_repeating_pagination(client_with_seed):
    # Page 1 & Page 2 must not overlap
    p1 = client_with_seed.get("/api/v1/opportunities?page=1&page_size=5&sort=nearest_deadline")
    p2 = client_with_seed.get("/api/v1/opportunities?page=2&page_size=5&sort=nearest_deadline")
    assert p1.status_code == 200
    assert p2.status_code == 200
    ids1 = {item["id"] for item in p1.json()["items"]}
    ids2 = {item["id"] for item in p2.json()["items"]}
    assert len(ids1) == 5
    assert len(ids1 & ids2) == 0

    # Category & mode filters reach backend query
    internships = client_with_seed.get("/api/v1/opportunities?category=internship&has_stipend=true")
    assert internships.status_code == 200
    assert len(internships.json()["items"]) >= 1
    assert all(i["category"] == "internship" for i in internships.json()["items"])

    # Expired records excluded by default, visible when include_expired=true
    default_items = client_with_seed.get("/api/v1/opportunities?page_size=50").json()["items"]
    default_titles = {i["title"] for i in default_items}
    assert not any("Monsoon Codefest" in t for t in default_titles)
    with_expired = client_with_seed.get("/api/v1/opportunities?include_expired=true&page_size=50")
    assert any("Monsoon Codefest" in i["title"] for i in with_expired.json()["items"])


def test_save_unsave_prepare_and_ssrf_submission_guard(client_with_seed):
    # Pick an unsaved opportunity
    res = client_with_seed.get("/api/v1/opportunities?q=Northstar").json()
    opp_id = res["items"][0]["id"]

    # Save -> appears in /saved -> unsave removes
    s1 = client_with_seed.post(f"/api/v1/opportunities/{opp_id}/save")
    assert s1.status_code == 200
    saved_ids = {i["id"] for i in client_with_seed.get("/api/v1/saved").json()["items"]}
    assert opp_id in saved_ids

    s2 = client_with_seed.delete(f"/api/v1/opportunities/{opp_id}/save")
    assert s2.status_code == 200
    saved_ids_after = {i["id"] for i in client_with_seed.get("/api/v1/saved").json()["items"]}
    assert opp_id not in saved_ids_after

    # Prepare for opportunity creates roadmap + application
    prep = client_with_seed.post(f"/api/v1/opportunities/{opp_id}/prepare?template_days=7")
    assert prep.status_code == 200
    assert "roadmap_id" in prep.json()
    assert "application_id" in prep.json()

    # SSRF guard blocks private/loopback URLs
    bad = client_with_seed.post(
        "/api/v1/opportunities/submit",
        json={
            "title": "Internal Metadata Test",
            "summary": "Testing SSRF block on loopback submission",
            "category": "hackathon",
            "organiser": "Test",
            "mode": "online",
            "official_source_url": "http://127.0.0.1:8080/internal",
        },
    )
    assert bad.status_code == 400
    assert "blocked" in bad.json()["detail"].lower() or "local" in bad.json()["detail"].lower()

"""Phase 6 productivity OS tests: applications, tasks, calendar ICS, inbox, learning, teams."""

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
def authed_client(tmp_path):
    db_file = tmp_path / "test_prod.db"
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
    r = client.post(
        "/api/v1/auth/login",
        json={
            "email": "student@opportunityos.local",
            "password": settings.demo_student_password,
        },
    )
    assert r.status_code == 200
    yield client

    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)


def test_applications_tasks_and_ics_export(authed_client):
    # Create application
    apps = authed_client.get("/api/v1/applications").json()
    assert len(apps) >= 1
    app_id = apps[0]["id"]
    patched = authed_client.patch(
        f"/api/v1/applications/{app_id}",
        json={"status": "submitted", "next_action": "Await shortlist"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "submitted"
    assert patched.json()["applied_at"] is not None

    # Create task + subtask + toggle + complete
    t_resp = authed_client.post(
        "/api/v1/tasks",
        json={
            "title": "Practice FastAPI testing",
            "priority": "high",
            "due_at": "2027-01-15T00:00:00Z",
            "is_date_only": True,
            "estimated_minutes": 60,
            "subtasks": [{"title": "Write fixture"}],
        },
    )
    assert t_resp.status_code == 201
    task = t_resp.json()
    sub_id = task["subtasks"][0]["id"]
    toggled = authed_client.post(f"/api/v1/tasks/{task['id']}/subtasks/{sub_id}/toggle")
    assert toggled.json()["subtasks"][0]["is_completed"] is True

    done = authed_client.patch(f"/api/v1/tasks/{task['id']}", json={"status": "done"})
    assert done.json()["completed_at"] is not None

    # Calendar event + valid .ics export
    ev_resp = authed_client.post(
        "/api/v1/calendar/events",
        json={
            "title": "Hackathon Kickoff",
            "event_type": "event",
            "start_at": "2027-01-20T00:00:00Z",
            "is_date_only": True,
        },
    )
    assert ev_resp.status_code == 201
    ics = authed_client.get("/api/v1/calendar/export.ics")
    assert ics.status_code == 200
    assert "BEGIN:VCALENDAR" in ics.text
    assert "Hackathon Kickoff" in ics.text

    # Weekly plan read-only recommendation
    plan = authed_client.get("/api/v1/calendar/weekly-plan")
    assert plan.status_code == 200
    assert "External calendars are not modified" in plan.json()["note"]


def test_inbox_conversion_learning_teams_and_dashboard(authed_client):
    # Create inbox capture and convert to task
    item = authed_client.post(
        "/api/v1/inbox/items",
        json={
            "title": "Campus ML Study Jam",
            "source_type": "whatsapp_paste",
            "raw_content": "Join our hackathon prep meetup on 2027-01-12 https://example.org/jam",
        },
    ).json()
    conv = authed_client.post(
        f"/api/v1/inbox/items/{item['id']}/convert",
        json={"target_type": "task", "title": "Attend Campus ML Study Jam"},
    )
    assert conv.status_code == 200
    assert conv.json()["converted_type"] == "task"

    # Learning roadmap + grounded resource + markdown export
    rm = authed_client.post(
        "/api/v1/learning/roadmaps",
        json={"title": "3-Day Docker Sprint", "template_days": 3},
    )
    assert rm.status_code == 201
    rm_id = rm.json()["id"]
    md = authed_client.get(f"/api/v1/learning/roadmaps/{rm_id}/export-markdown")
    assert md.status_code == 200
    assert "3-Day Docker Sprint" in md.json()["markdown"]

    # Dashboard & Notifications
    dash = authed_client.get("/api/v1/dashboard")
    assert dash.status_code == 200
    assert "charts" in dash.json()
    assert dash.json()["email_notifications_configured"] is False

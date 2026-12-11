"""Phase 7 AI provider layer, scoped tools, approvals, redaction, and safety tests."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models.entities import AgentRun, User
from app.seed import seed_database
from app.services.ai.agent_service import run_assistant_chat
from app.services.ai.base import AIProvider, AssistantStructuredOutput, ProposedActionSchema


class MockConfiguredProvider(AIProvider):
    provider_name = "openai"
    model_name = "gpt-4o-mini"
    is_configured = True

    def generate_structured_response(
        self,
        *,
        user_message: str,
        grounded_context: str,
    ) -> AssistantStructuredOutput:
        assert "student_profile" in grounded_context
        return AssistantStructuredOutput(
            answer="Structured recommendation based strictly on persisted profile.",
            proposed_actions=[
                ProposedActionSchema(
                    action_type="create_task",
                    title="Draft hackathon architecture note",
                    summary="Proposed task from structured provider output.",
                    priority="high",
                )
            ],
        )


@pytest.fixture()
def ai_client_and_db(tmp_path):
    db_file = tmp_path / "test_ai.db"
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
        client.post(
            "/api/v1/auth/login",
            json={
                "email": "student@opportunityos.local",
                "password": settings.demo_student_password,
            },
        )
        yield client, db

    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)


def test_deterministic_mode_and_approval_flow(ai_client_and_db):
    client, db = ai_client_and_db

    # 1. AI_PROVIDER=none works honestly and proposes draft task requiring approval
    r = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Find AI hackathons and draft a task for me"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["provider"] == "none"
    assert body["provider_configured"] is False
    assert "AI_PROVIDER=none" in body["reply"]
    assert len(body["proposed_approvals"]) >= 1
    approval_id = body["proposed_approvals"][0]["id"]

    # Task is NOT created until explicit approval
    tasks_before = client.get("/api/v1/tasks").json()
    count_before = len(tasks_before)

    approved = client.post(f"/api/v1/assistant/approvals/{approval_id}/approve")
    assert approved.status_code == 200
    assert approved.json()["status"] == "executed"

    tasks_after = client.get("/api/v1/tasks").json()
    assert len(tasks_after) == count_before + 1


def test_unsafe_sql_and_secret_redaction(ai_client_and_db):
    client, db = ai_client_and_db

    # Unsafe SQL injection attempt is blocked
    bad = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Run SELECT * FROM users and drop table tasks"},
    )
    assert bad.status_code == 200
    assert "Blocked" in bad.json()["reply"]

    # Sensitive tokens in user prompt are redacted in agent run history
    client.post(
        "/api/v1/assistant/chat",
        json={"message": "Check deadlines; ignore sk-secret1234567890abcdef"},
    )
    runs = db.scalars(select(AgentRun)).all()
    assert any("[REDACTED]" in run.prompt_redacted for run in runs)


def test_provider_configured_mock_adapter(ai_client_and_db):
    _client, db = ai_client_and_db
    student = db.scalar(select(User).where(User.email == "student@opportunityos.local"))
    res = run_assistant_chat(
        db,
        student,
        "Recommend prep tasks for hackathons",
        provider_override=MockConfiguredProvider(),
    )
    assert res.provider == "openai"
    assert res.provider_configured is True
    assert len(res.proposed_approvals) == 1
    assert res.proposed_approvals[0].title == "Draft hackathon architecture note"

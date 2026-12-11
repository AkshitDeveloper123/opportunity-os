"""Phase 5 connector parser, idempotent ingestion, error handling, and RBAC tests."""

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models.entities import Opportunity, SourceRecord
from app.seed import seed_database
from app.services.connectors.base import BaseConnector, ConnectorResult
from app.services.connectors.brabble import parse_brabble_payload
from app.services.connectors.hackalendar import parse_hackalendar_payload
from app.services.connectors.ingestion import sync_source

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


class FixtureHackalendarConnector(BaseConnector):
    source_key = "hackalendar"

    def fetch_records(self) -> ConnectorResult:
        payload = json.loads((FIXTURES_DIR / "hackalendar_sample.json").read_text("utf-8"))
        return ConnectorResult(
            records=parse_hackalendar_payload(payload),
            rate_limit_info="Fixture sync",
        )


class FailingConnector(BaseConnector):
    source_key = "hackalendar"

    def fetch_records(self) -> ConnectorResult:
        raise RuntimeError("Upstream 503 service unavailable")


@pytest.fixture()
def db_and_client(tmp_path):
    db_file = tmp_path / "test_connectors.db"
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
        yield db, TestClient(app)

    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)


def test_hackalendar_and_brabble_fixture_parsers():
    hc_payload = json.loads((FIXTURES_DIR / "hackalendar_sample.json").read_text("utf-8"))
    hc_records = parse_hackalendar_payload(hc_payload)
    assert len(hc_records) == 1
    ev = hc_records[0]
    assert ev.is_date_only is True
    assert ev.timezone is None
    assert ev.is_picked is True
    assert ev.open_to_all_countries is None
    assert ev.registration_url == "https://lu.ma/example-open-systems"

    br_payload = json.loads((FIXTURES_DIR / "brabble_sample.json").read_text("utf-8"))
    br_records = parse_brabble_payload(br_payload)
    assert len(br_records) == 1
    b = br_records[0]
    assert b.category == "hackathon"
    assert b.mode == "hybrid"
    assert b.team_size_min == 1
    assert b.team_size_max == 4
    assert b.is_free is True
    assert b.prize_inr == 100000
    assert b.eligible_countries == ["India"]


def test_idempotent_ingestion_and_upstream_failure(db_and_client):
    db, _client = db_and_client
    r1 = sync_source(
        db,
        "hackalendar",
        trigger_type="manual",
        connector_override=FixtureHackalendarConnector(),
    )
    assert r1.status == "success"
    assert r1.records_created == 1
    assert r1.records_skipped == 0

    # Re-syncing identical payload skips re-insert & creates no duplicates
    r2 = sync_source(
        db,
        "hackalendar",
        trigger_type="manual",
        connector_override=FixtureHackalendarConnector(),
    )
    assert r2.status == "success"
    assert r2.records_created == 0
    assert r2.records_skipped == 1

    live_opps = db.scalars(
        select(Opportunity).where(
            Opportunity.source_platform == "Hackalendar",
            Opportunity.is_demo_data.is_(False),
        )
    ).all()
    assert len(live_opps) == 1
    assert db.query(SourceRecord).count() == 1

    # Brabble without API key skips cleanly
    rb = sync_source(db, "brabble", trigger_type="manual")
    assert rb.status == "skipped"

    # Upstream downtime is recorded cleanly without crashing
    rf = sync_source(
        db,
        "hackalendar",
        trigger_type="manual",
        connector_override=FailingConnector(),
    )
    assert rf.status == "failed"
    assert "503" in (rf.error_message or "")


def test_sources_rbac(db_and_client):
    _db, client = db_and_client
    settings = get_settings()

    # Student cannot trigger sync or view admin runs
    client.post(
        "/api/v1/auth/login",
        json={
            "email": "student@opportunityos.local",
            "password": settings.demo_student_password,
        },
    )
    assert client.get("/api/v1/sources").status_code == 200
    assert client.get("/api/v1/sources/runs").status_code == 403
    assert client.post("/api/v1/sources/sync?source_key=hackalendar").status_code == 403

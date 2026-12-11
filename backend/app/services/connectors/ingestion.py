import re
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.entities import (
    Opportunity,
    OpportunityRequirement,
    OpportunitySource,
    OpportunityTag,
    SourceRecord,
    SourceSyncRun,
)
from app.services.connectors.base import BaseConnector, NormalizedOpportunity
from app.services.connectors.brabble import BrabbleConnector
from app.services.connectors.hackalendar import HackalendarConnector

logger = get_logger("opportunityos.ingestion")


def _slugify(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.strip().lower()).strip("-")
    return f"{base[:180] or 'opportunity'}-{str(uuid4())[:8]}"


def _get_connector(key: str) -> BaseConnector | None:
    if key == "hackalendar":
        return HackalendarConnector()
    if key == "brabble":
        return BrabbleConnector()
    return None


def _upsert_normalized(
    db: Session, source: OpportunitySource, item: NormalizedOpportunity
) -> str:
    """Upsert SourceRecord + canonical Opportunity idempotently; returns created|updated|skipped."""
    now = datetime.now(UTC)
    raw_hash = item.raw_record_hash
    fingerprint = item.dedup_fingerprint

    src_rec = db.scalar(
        select(SourceRecord).where(
            SourceRecord.source_id == source.id,
            SourceRecord.external_id == item.external_id,
        )
    )
    if src_rec and src_rec.raw_record_hash == raw_hash and src_rec.opportunity_id:
        opp = db.get(Opportunity, src_rec.opportunity_id)
        if opp:
            opp.last_checked_at = item.last_checked_at or now
        return "skipped"

    opp: Opportunity | None = None
    if src_rec and src_rec.opportunity_id:
        opp = db.get(Opportunity, src_rec.opportunity_id)
    if not opp:
        opp = db.scalar(
            select(Opportunity).where(
                Opportunity.dedup_fingerprint == fingerprint,
                Opportunity.is_demo_data.is_(False),
            )
        )

    action = "updated"
    if not opp:
        action = "created"
        opp = Opportunity(
            title=item.title,
            slug=_slugify(item.title),
            summary=item.summary,
            description=item.description,
            category=item.category,
            organiser=item.organiser,
            organiser_type=item.organiser_type,
            mode=item.mode,
            country=item.country,
            country_code=item.country_code,
            state=item.state,
            city=item.city,
            venue=item.venue,
            application_open_at=item.application_open_at,
            application_deadline_at=item.application_deadline_at,
            event_start_at=item.event_start_at,
            event_end_at=item.event_end_at,
            timezone=item.timezone,
            is_date_only=item.is_date_only,
            temporal_precision=item.temporal_precision,
            is_free=item.is_free,
            fee_amount=item.fee_amount,
            stipend_text=item.stipend_text,
            stipend_inr=item.stipend_inr,
            prize_text=item.prize_text,
            prize_inr=item.prize_inr,
            team_size_min=item.team_size_min,
            team_size_max=item.team_size_max,
            beginner_friendly=item.beginner_friendly,
            official_source_url=item.official_source_url,
            registration_url=item.registration_url,
            source_platform=item.source_platform,
            source_id=source.id,
            raw_record_hash=raw_hash,
            dedup_fingerprint=fingerprint,
            is_demo_data=False,
            is_picked=item.is_picked,
            verification_status="verified",
            last_checked_at=item.last_checked_at or now,
        )
        db.add(opp)
        db.flush()

        for tag in dict.fromkeys(item.tags[:12]):
            db.add(OpportunityTag(opportunity_id=opp.id, tag=tag))

        db.add(
            OpportunityRequirement(
                opportunity_id=opp.id,
                open_to_all_countries=item.open_to_all_countries,
                eligible_countries=item.eligible_countries,
                source_eligibility_text=item.source_eligibility_text,
            )
        )
    else:
        # Preserve explicit admin rejection/expiration if set manually
        if opp.verification_status not in {"rejected", "expired"}:
            opp.title = item.title
            opp.summary = item.summary
            opp.description = item.description
            opp.mode = item.mode
            opp.country = item.country
            opp.country_code = item.country_code
            opp.city = item.city
            opp.application_deadline_at = item.application_deadline_at
            opp.event_start_at = item.event_start_at
            opp.event_end_at = item.event_end_at
            opp.timezone = item.timezone
            opp.is_date_only = item.is_date_only
            opp.is_free = item.is_free
            opp.fee_amount = item.fee_amount
            opp.prize_text = item.prize_text
            opp.official_source_url = item.official_source_url
            opp.registration_url = item.registration_url
            opp.is_picked = item.is_picked
            opp.raw_record_hash = raw_hash
        opp.last_checked_at = item.last_checked_at or now

    if not src_rec:
        db.add(
            SourceRecord(
                source_id=source.id,
                external_id=item.external_id,
                source_url=item.official_source_url or item.registration_url,
                raw_payload=item.raw_payload,
                raw_record_hash=raw_hash,
                dedup_fingerprint=fingerprint,
                fetched_at=now,
                opportunity_id=opp.id,
            )
        )
    else:
        src_rec.raw_payload = item.raw_payload
        src_rec.raw_record_hash = raw_hash
        src_rec.fetched_at = now
        src_rec.opportunity_id = opp.id

    return action


def sync_source(
    db: Session,
    source_key: str,
    *,
    trigger_type: str = "manual",
    worker_mode: str = "in_process",
    connector_override: BaseConnector | None = None,
) -> SourceSyncRun:
    settings = get_settings()
    source = db.scalar(select(OpportunitySource).where(OpportunitySource.key == source_key))
    if not source:
        raise ValueError(f"Unknown source key: {source_key}")

    now = datetime.now(UTC)
    run = SourceSyncRun(
        source_id=source.id,
        status="running",
        trigger_type=trigger_type,
        worker_mode=worker_mode,
        started_at=now,
    )
    db.add(run)
    db.flush()

    if source_key == "brabble" and not settings.brabble_api_key and connector_override is None:
        run.status = "skipped"
        run.error_message = "BRABBLE_API_KEY is not configured; skipped external request."
        run.finished_at = datetime.now(UTC)
        source.last_sync_at = run.finished_at
        source.last_error = run.error_message
        db.commit()
        db.refresh(run)
        return run

    if (
        source_key == "hackalendar"
        and not settings.hackalendar_enabled
        and connector_override is None
    ):
        run.status = "skipped"
        run.error_message = "HACKALENDAR_ENABLED=false."
        run.finished_at = datetime.now(UTC)
        db.commit()
        db.refresh(run)
        return run

    connector = connector_override or _get_connector(source_key)
    if not connector:
        run.status = "skipped"
        run.error_message = f"Source {source_key} has no remote feed adapter."
        run.finished_at = datetime.now(UTC)
        db.commit()
        db.refresh(run)
        return run

    try:
        result = connector.fetch_records()
        created = 0
        updated = 0
        skipped = 0
        for rec in result.records:
            outcome = _upsert_normalized(db, source, rec)
            if outcome == "created":
                created += 1
            elif outcome == "updated":
                updated += 1
            else:
                skipped += 1

        finished = datetime.now(UTC)
        run.status = "success"
        run.records_fetched = len(result.records)
        run.records_created = created
        run.records_updated = updated
        run.records_skipped = skipped
        run.finished_at = finished

        source.last_sync_at = finished
        source.last_success_at = finished
        source.last_error = None
        if result.rate_limit_info:
            source.rate_limit_info = result.rate_limit_info

        db.commit()
        db.refresh(run)
        logger.info(
            "Connector sync finished",
            extra={
                "extra_data": {
                    "source": source_key,
                    "fetched": run.records_fetched,
                    "created": created,
                    "updated": updated,
                }
            },
        )
        return run
    except Exception as exc:
        finished = datetime.now(UTC)
        run.status = "failed"
        run.error_message = str(exc)[:800]
        run.finished_at = finished
        source.last_sync_at = finished
        source.last_error = run.error_message
        db.commit()
        db.refresh(run)
        logger.warning(
            "Connector sync failed",
            extra={"extra_data": {"source": source_key, "error": run.error_message}},
        )
        return run

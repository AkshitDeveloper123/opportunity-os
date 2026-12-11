from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.config import get_settings
from app.core.database import get_db
from app.models.entities import Opportunity, OpportunitySource, SourceSyncRun, User
from app.schemas.productivity import SourceStatusResponse, SyncRunResponse
from app.worker.tasks import run_sync_job

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("", response_model=list[SourceStatusResponse])
def list_sources(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    settings = get_settings()
    sources = db.scalars(select(OpportunitySource).order_by(OpportunitySource.key.asc())).all()
    out: list[SourceStatusResponse] = []
    for src in sources:
        total = (
            db.scalar(
                select(func.count(Opportunity.id)).where(Opportunity.source_id == src.id)
            )
            or 0
        )
        auth_ok = True
        if src.key == "brabble":
            auth_ok = bool(settings.brabble_api_key)
        out.append(
            SourceStatusResponse(
                id=src.id,
                key=src.key,
                name=src.name,
                base_url=src.base_url,
                api_url=src.api_url,
                is_enabled=src.is_enabled,
                requires_api_key=src.requires_api_key,
                auth_configured=auth_ok,
                last_sync_at=src.last_sync_at,
                last_success_at=src.last_success_at,
                last_error=src.last_error,
                rate_limit_info=src.rate_limit_info,
                attribution_text=src.attribution_text,
                total_opportunities=total,
            )
        )
    return out


@router.get("/runs", response_model=list[SyncRunResponse])
def list_sync_runs(
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    runs = db.scalars(
        select(SourceSyncRun).order_by(SourceSyncRun.started_at.desc()).limit(limit)
    ).all()
    src_map = {s.id: s.key for s in db.scalars(select(OpportunitySource)).all()}
    return [
        SyncRunResponse(
            id=r.id,
            source_id=r.source_id,
            source_key=src_map.get(r.source_id, "unknown"),
            status=r.status,
            trigger_type=r.trigger_type,
            worker_mode=r.worker_mode,
            records_fetched=r.records_fetched,
            records_created=r.records_created,
            records_updated=r.records_updated,
            records_skipped=r.records_skipped,
            error_message=r.error_message,
            started_at=r.started_at,
            finished_at=r.finished_at,
        )
        for r in runs
    ]


@router.post("/sync")
def trigger_manual_sync(
    source_key: str = Query(default="hackalendar", pattern="^(all|hackalendar|brabble)$"),
    _admin: User = Depends(require_admin),
):
    return run_sync_job(source_key, trigger_type="manual")

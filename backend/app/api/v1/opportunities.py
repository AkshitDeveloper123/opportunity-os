from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.opportunity import (
    EligibilityReportResponse,
    OpportunityDetailResponse,
    OpportunityListResponse,
    ReportOpportunityRequest,
    SubmitOpportunityRequest,
)
from app.services.opportunity_service import (
    dismiss_opportunity,
    get_opportunity_detail,
    list_opportunities,
    prepare_for_opportunity,
    report_opportunity,
    save_opportunity,
    submit_opportunity,
    unsave_opportunity,
)

router = APIRouter(tags=["opportunities"])


@router.get("/opportunities", response_model=OpportunityListResponse)
def get_opportunities(
    q: str | None = None,
    category: str | None = None,
    topic: str | None = None,
    country: str | None = None,
    state: str | None = None,
    city: str | None = None,
    mode: str | None = None,
    deadline_window: str | None = None,
    event_date_from: datetime | None = None,
    event_date_to: datetime | None = None,
    free_only: bool | None = None,
    has_stipend: bool | None = None,
    beginner_friendly: bool | None = None,
    source_platform: str | None = None,
    eligibility_status: str | None = None,
    include_expired: bool = False,
    sort: str = "relevance",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    return list_opportunities(
        db,
        user=current_user,
        q=q,
        category=category,
        topic=topic,
        country=country,
        state=state,
        city=city,
        mode=mode,
        deadline_window=deadline_window,
        event_date_from=event_date_from,
        event_date_to=event_date_to,
        free_only=free_only,
        has_stipend=has_stipend,
        beginner_friendly=beginner_friendly,
        source_platform=source_platform,
        eligibility_status=eligibility_status,
        include_expired=include_expired,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/saved", response_model=OpportunityListResponse)
def get_saved_opportunities(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_opportunities(
        db,
        user=current_user,
        saved_only=True,
        include_expired=True,
        sort="nearest_deadline",
        page=page,
        page_size=page_size,
    )


@router.post("/opportunities/submit", response_model=OpportunityDetailResponse, status_code=201)
def submit_new_opportunity(
    payload: SubmitOpportunityRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return submit_opportunity(db, current_user, payload)


@router.get("/opportunities/{opp_id}", response_model=OpportunityDetailResponse)
def get_opportunity_by_id(
    opp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    return get_opportunity_detail(db, opp_id, current_user)


@router.get("/opportunities/{opp_id}/eligibility", response_model=EligibilityReportResponse)
def get_opportunity_eligibility(
    opp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    detail = get_opportunity_detail(db, opp_id, current_user)
    return detail.eligibility_report


@router.post("/opportunities/{opp_id}/save")
def save_opp(
    opp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return save_opportunity(db, current_user, opp_id)


@router.delete("/opportunities/{opp_id}/save")
def unsave_opp(
    opp_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return unsave_opportunity(db, current_user, opp_id)


@router.post("/opportunities/{opp_id}/dismiss")
def dismiss_opp(
    opp_id: UUID,
    reason: str = "hidden",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return dismiss_opportunity(db, current_user, opp_id, reason=reason)


@router.post("/opportunities/{opp_id}/report")
def report_opp(
    opp_id: UUID,
    payload: ReportOpportunityRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return report_opportunity(db, current_user, opp_id, payload)


@router.post("/opportunities/{opp_id}/prepare")
def prepare_opp(
    opp_id: UUID,
    template_days: int = Query(default=7, ge=3, le=30),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    days = template_days if template_days in {3, 7, 30} else 7
    return prepare_for_opportunity(db, current_user, opp_id, template_days=days)

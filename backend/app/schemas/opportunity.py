from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ScoreBreakdown(BaseModel):
    category_fit: int = 0
    interests_and_topics: int = 0
    skills_overlap: int = 0
    mode_fit: int = 0
    location_fit: int = 0
    cost_and_stipend_fit: int = 0
    beginner_fit: int = 0
    total: int = 0
    weights_note: str = (
        "Relevance weights: category(20), topics(20), skills(25), mode(15), "
        "location(10), cost/stipend(5), beginner(5). Never indicates acceptance probability."
    )


class EligibilityReportResponse(BaseModel):
    opportunity_id: UUID
    status: Literal["eligible", "likely_eligible", "uncertain", "not_eligible"]
    relevance_score: int
    urgency_label: str
    reliability_label: str
    effort_hours: int | None = None
    passed_reasons: list[str] = Field(default_factory=list)
    failed_reasons: list[str] = Field(default_factory=list)
    unknown_reasons: list[str] = Field(default_factory=list)
    match_reasons: list[str] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown
    missing_profile_fields: list[str] = Field(default_factory=list)
    computed_at: datetime


class OpportunityRequirementResponse(BaseModel):
    open_to_all_countries: bool | None = None
    eligible_countries: list[str] | None = None
    eligible_states: list[str] | None = None
    eligible_cities: list[str] | None = None
    required_nationalities: list[str] | None = None
    min_age: int | None = None
    max_age: int | None = None
    allowed_degrees: list[str] | None = None
    allowed_branches: list[str] | None = None
    min_academic_year: int | None = None
    max_academic_year: int | None = None
    student_only: bool | None = None
    team_required: bool | None = None
    source_eligibility_text: str | None = None

    model_config = {"from_attributes": True}


class OpportunitySkillItem(BaseModel):
    skill_id: UUID
    slug: str
    name: str
    requirement_level: str


class OpportunityListItem(BaseModel):
    id: UUID
    title: str
    slug: str
    summary: str
    category: str
    organiser: str
    organiser_type: str | None = None
    mode: str
    country: str | None = None
    country_code: str | None = None
    state: str | None = None
    city: str | None = None
    application_deadline_at: datetime | None = None
    event_start_at: datetime | None = None
    event_end_at: datetime | None = None
    timezone: str | None = None
    is_date_only: bool = False
    is_free: bool | None = None
    fee_amount: str | None = None
    stipend_text: str | None = None
    stipend_inr: int | None = None
    prize_text: str | None = None
    prize_inr: int | None = None
    team_size_min: int | None = None
    team_size_max: int | None = None
    beginner_friendly: bool | None = None
    preparation_effort_hours: int | None = None
    official_source_url: str | None = None
    registration_url: str | None = None
    source_platform: str
    is_demo_data: bool
    is_picked: bool = False
    verification_status: str
    is_expired: bool = False
    last_checked_at: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    skills: list[OpportunitySkillItem] = Field(default_factory=list)
    is_saved: bool = False
    eligibility_status: str = "uncertain"
    relevance_score: int = 0
    urgency_label: str = "Unknown deadline"
    reliability_label: str = "Sample listing"
    match_reasons: list[str] = Field(default_factory=list)


class OpportunityDetailResponse(OpportunityListItem):
    description: str
    venue: str | None = None
    application_open_at: datetime | None = None
    temporal_precision: dict | None = None
    requirements: OpportunityRequirementResponse | None = None
    eligibility_report: EligibilityReportResponse
    created_at: datetime
    updated_at: datetime


class OpportunityListResponse(BaseModel):
    items: list[OpportunityListItem]
    total: int
    page: int
    page_size: int
    has_more: bool


class ReportOpportunityRequest(BaseModel):
    reason: Literal[
        "expired",
        "broken_link",
        "inaccurate_eligibility",
        "duplicate",
        "spam",
        "other",
    ]
    details: str | None = Field(default=None, max_length=1000)


class SubmitOpportunityRequest(BaseModel):
    title: str = Field(min_length=4, max_length=240)
    summary: str = Field(min_length=10, max_length=1000)
    description: str | None = Field(default=None, max_length=5000)
    category: str = "hackathon"
    organiser: str = Field(min_length=2, max_length=180)
    mode: Literal["online", "in_person", "hybrid"] = "online"
    country: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    official_source_url: str = Field(min_length=8, max_length=1024)
    registration_url: str | None = Field(default=None, max_length=1024)
    application_deadline_at: datetime | None = None
    event_start_at: datetime | None = None
    is_free: bool | None = None
    fee_amount: str | None = Field(default=None, max_length=80)
    tags: list[str] = Field(default_factory=list)
    source_eligibility_text: str | None = Field(default=None, max_length=1000)

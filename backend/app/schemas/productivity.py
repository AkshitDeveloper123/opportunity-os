from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ApplicationCreate(BaseModel):
    opportunity_id: UUID | None = None
    title_override: str | None = Field(default=None, max_length=240)
    status: str = "interested"
    notes: str | None = Field(default=None, max_length=4000)
    next_action: str | None = Field(default=None, max_length=240)
    next_action_due_at: datetime | None = None
    external_link: str | None = Field(default=None, max_length=1024)


class ApplicationUpdate(BaseModel):
    status: str | None = None
    notes: str | None = Field(default=None, max_length=4000)
    next_action: str | None = Field(default=None, max_length=240)
    next_action_due_at: datetime | None = None
    external_link: str | None = Field(default=None, max_length=1024)
    applied_at: datetime | None = None


class ApplicationResponse(BaseModel):
    id: UUID
    user_id: UUID
    opportunity_id: UUID | None = None
    opportunity_title: str | None = None
    opportunity_deadline: datetime | None = None
    opportunity_is_demo: bool = False
    title_override: str | None = None
    status: str
    notes: str | None = None
    next_action: str | None = None
    next_action_due_at: datetime | None = None
    external_link: str | None = None
    applied_at: datetime | None = None
    linked_task_count: int = 0
    created_at: datetime
    updated_at: datetime


class SubtaskInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    is_completed: bool = False


class SubtaskResponse(BaseModel):
    id: UUID
    task_id: UUID
    title: str
    is_completed: bool
    position: int

    model_config = {"from_attributes": True}


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=3000)
    category: str = "general"
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    status: Literal["todo", "in_progress", "done"] = "todo"
    due_at: datetime | None = None
    is_date_only: bool = False
    estimated_minutes: int | None = Field(default=None, ge=5, le=2400)
    opportunity_id: UUID | None = None
    application_id: UUID | None = None
    team_id: UUID | None = None
    subtasks: list[SubtaskInput] = Field(default_factory=list)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=3000)
    category: str | None = None
    priority: Literal["low", "medium", "high", "urgent"] | None = None
    status: Literal["todo", "in_progress", "done"] | None = None
    due_at: datetime | None = None
    is_date_only: bool | None = None
    estimated_minutes: int | None = Field(default=None, ge=5, le=2400)


class TaskResponse(BaseModel):
    id: UUID
    user_id: UUID
    opportunity_id: UUID | None = None
    application_id: UUID | None = None
    team_id: UUID | None = None
    title: str
    description: str | None = None
    category: str
    priority: str
    status: str
    due_at: datetime | None = None
    is_date_only: bool
    estimated_minutes: int | None = None
    completed_at: datetime | None = None
    subtasks: list[SubtaskResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class CalendarEventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=2000)
    event_type: Literal["deadline", "event", "prep_block", "reminder", "custom"] = "custom"
    start_at: datetime
    end_at: datetime | None = None
    timezone: str = "Asia/Kolkata"
    is_date_only: bool = False
    location: str | None = Field(default=None, max_length=200)
    opportunity_id: UUID | None = None
    task_id: UUID | None = None


class CalendarEventResponse(BaseModel):
    id: UUID
    user_id: UUID
    opportunity_id: UUID | None = None
    task_id: UUID | None = None
    title: str
    description: str | None = None
    event_type: str
    start_at: datetime
    end_at: datetime | None = None
    timezone: str
    is_date_only: bool
    location: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class WeeklyPlanSuggestion(BaseModel):
    day_label: str
    task_id: UUID | None = None
    title: str
    estimated_minutes: int
    reason: str


class WeeklyPlanResponse(BaseModel):
    weekly_availability_hours: int
    total_planned_minutes: int
    note: str
    suggestions: list[WeeklyPlanSuggestion]


class InboxItemCreate(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    source_type: Literal[
        "manual_paste",
        "url_capture",
        "community_forward",
        "email_excerpt",
        "whatsapp_paste",
    ] = "manual_paste"
    source_label: str | None = Field(default=None, max_length=160)
    source_url: str | None = Field(default=None, max_length=1024)
    raw_content: str = Field(min_length=5, max_length=10000)
    captured_at: datetime | None = None


class InboxItemUpdate(BaseModel):
    status: Literal["unread", "read", "reviewed", "converted", "archived"] | None = None
    extracted_payload: dict[str, Any] | None = None


class InboxConvertRequest(BaseModel):
    target_type: Literal["task", "opportunity_submission"]
    title: str = Field(min_length=2, max_length=240)
    summary: str | None = Field(default=None, max_length=2000)
    due_at: datetime | None = None
    category: str | None = None
    organiser: str | None = None
    mode: Literal["online", "in_person", "hybrid"] = "online"
    official_source_url: str | None = None


class InboxItemResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    source_type: str
    source_label: str | None = None
    source_url: str | None = None
    raw_content: str
    extracted_payload: dict[str, Any] | None = None
    status: str
    converted_type: str | None = None
    converted_entity_id: UUID | None = None
    captured_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class LearningResourceInput(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    url: str | None = Field(default=None, max_length=1024)
    resource_type: Literal["docs", "article", "video", "practice", "note"] = "docs"
    notes: str | None = Field(default=None, max_length=1000)


class LearningResourceUpdate(BaseModel):
    is_completed: bool | None = None
    title: str | None = None
    notes: str | None = None


class LearningResourceResponse(BaseModel):
    id: UUID
    roadmap_id: UUID
    title: str
    url: str | None = None
    resource_type: str
    notes: str | None = None
    is_completed: bool
    is_grounded: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class LearningRoadmapCreate(BaseModel):
    opportunity_id: UUID | None = None
    title: str | None = Field(default=None, max_length=240)
    template_days: Literal[3, 7, 30] = 7
    goal_summary: str | None = Field(default=None, max_length=2000)


class LearningRoadmapUpdate(BaseModel):
    title: str | None = None
    goal_summary: str | None = None
    milestones: list[dict[str, Any]] | None = None


class LearningRoadmapResponse(BaseModel):
    id: UUID
    user_id: UUID
    opportunity_id: UUID | None = None
    title: str
    template_days: int
    goal_summary: str | None = None
    known_skill_gaps: list[str]
    unknown_skill_checks: list[str]
    milestones: list[dict[str, Any]]
    ai_generated: bool
    ai_notice: str
    markdown_prompt_cache: str | None = None
    resources: list[LearningResourceResponse]
    created_at: datetime
    updated_at: datetime


class TeamMemberAdd(BaseModel):
    user_id: UUID | None = None
    display_name: str = Field(min_length=2, max_length=140)
    role: Literal["leader", "backend", "frontend", "ml", "design", "member"] = "member"
    notes: str | None = Field(default=None, max_length=500)


class TeamMemberResponse(BaseModel):
    id: UUID
    team_id: UUID
    user_id: UUID | None = None
    display_name: str
    role: str
    invite_status: str
    notes: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TeamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1500)
    opportunity_id: UUID | None = None
    looking_for_roles: list[str] = Field(default_factory=list)


class TeamResponse(BaseModel):
    id: UUID
    owner_user_id: UUID
    opportunity_id: UUID | None = None
    opportunity_title: str | None = None
    name: str
    description: str | None = None
    looking_for_roles: list[str]
    members: list[TeamMemberResponse]
    tasks_count: int = 0
    created_at: datetime


class AchievementCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    issuer: str = Field(min_length=2, max_length=160)
    category: Literal[
        "hackathon_win",
        "finalist",
        "certification",
        "project",
        "open_source",
        "scholarship",
        "other",
    ] = "project"
    achieved_on: date | None = None
    credential_url: str | None = Field(default=None, max_length=1024)
    description: str | None = Field(default=None, max_length=1500)
    opportunity_id: UUID | None = None


class AchievementResponse(BaseModel):
    id: UUID
    user_id: UUID
    opportunity_id: UUID | None = None
    title: str
    issuer: str
    category: str
    achieved_on: date | None = None
    credential_url: str | None = None
    description: str | None = None
    is_self_reported: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationResponse(BaseModel):
    id: UUID
    category: str
    title: str
    body: str
    link_url: str | None = None
    is_read: bool
    delivered_channels: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ActionApprovalResponse(BaseModel):
    id: UUID
    action_type: str
    title: str
    summary: str
    payload: dict[str, Any]
    autonomy_tier: str
    status: str
    executed_entity_id: UUID | None = None
    created_at: datetime
    reviewed_at: datetime | None = None

    model_config = {"from_attributes": True}


class AgentRunResponse(BaseModel):
    id: UUID
    provider: str
    model_name: str | None = None
    prompt_redacted: str
    response_summary: str
    tool_calls_log: list[dict[str, Any]]
    data_freshness_label: str
    status: str
    latency_ms: int | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AssistantChatResponse(BaseModel):
    provider: str
    provider_configured: bool
    reply: str
    data_freshness_label: str
    tool_calls: list[dict[str, Any]]
    proposed_approvals: list[ActionApprovalResponse]
    run_id: UUID


class SourceStatusResponse(BaseModel):
    id: UUID
    key: str
    name: str
    base_url: str
    api_url: str | None = None
    is_enabled: bool
    requires_api_key: bool
    auth_configured: bool
    last_sync_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error: str | None = None
    rate_limit_info: str | None = None
    attribution_text: str | None = None
    total_opportunities: int = 0


class SyncRunResponse(BaseModel):
    id: UUID
    source_id: UUID
    source_key: str
    status: str
    trigger_type: str
    worker_mode: str
    records_fetched: int
    records_created: int
    records_updated: int
    records_skipped: int
    error_message: str | None = None
    started_at: datetime
    finished_at: datetime | None = None


class AdminReviewActionRequest(BaseModel):
    action: Literal["approve", "reject", "expire", "merge"]
    review_notes: str | None = Field(default=None, max_length=1000)
    merge_target_id: UUID | None = None
    title: str | None = None
    summary: str | None = None

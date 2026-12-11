import json
import re
import time
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import redact_dict, redact_sensitive
from app.models.entities import ActionApproval, AgentRun, CalendarEvent, Task, User
from app.schemas.productivity import (
    ActionApprovalResponse,
    AgentRunResponse,
    AssistantChatResponse,
)
from app.services.ai.base import AIProvider, AssistantStructuredOutput
from app.services.ai.gemini_adapter import GeminiProvider
from app.services.ai.openai_adapter import OpenAIProvider
from app.services.ai.tools import (
    tool_create_task_draft,
    tool_generate_preparation_plan,
    tool_get_student_profile,
    tool_get_upcoming_deadlines,
    tool_search_opportunities,
)
from app.services.opportunity_service import prepare_for_opportunity

UNSAFE_REQUEST_PATTERN = re.compile(
    r"\b(drop\s+table|select\s+\*\s+from|rm\s+-rf|powershell|bash|execute\s+sql|/etc/passwd)\b",
    re.IGNORECASE,
)


def get_active_provider() -> AIProvider | None:
    settings = get_settings()
    if settings.ai_provider == "openai" and settings.openai_api_key:
        return OpenAIProvider()
    if settings.ai_provider == "gemini" and settings.gemini_api_key:
        return GeminiProvider()
    return None


def _compute_freshness_label(items: list[dict]) -> str:
    if not items:
        return "sample_data"
    has_demo = any(i.get("is_demo_data") for i in items)
    has_live = any(not i.get("is_demo_data") for i in items)
    if has_demo and has_live:
        return "mixed"
    if has_live:
        return "cached_source"
    return "sample_data"


def _run_deterministic_assistant(
    message: str,
    profile_data: dict,
    search_data: dict,
    deadlines_data: dict,
) -> AssistantStructuredOutput:
    lower = message.lower()
    items = search_data.get("items") or []
    tasks_due = deadlines_data.get("tasks_due") or []
    opps_due = deadlines_data.get("opportunities_due") or []

    lines: list[str] = [
        "Local deterministic mode (`AI_PROVIDER=none` — no external LLM API is enabled)."
    ]
    if "deadline" in lower or "due" in lower or "closing" in lower or "week" in lower:
        lines.append(
            f"Upcoming opportunity deadlines ({len(opps_due)}): "
            + (
                "; ".join(f"{o['title']} ({o['urgency']})" for o in opps_due[:3])
                if opps_due
                else "none within 14 days."
            )
        )
        lines.append(
            f"Pending tasks due soon ({len(tasks_due)}): "
            + (
                "; ".join(f"{t['title']} [{t['priority']}]" for t in tasks_due[:3])
                if tasks_due
                else "none."
            )
        )
    elif "eligib" in lower or "profile" in lower:
        missing = profile_data.get("missing_for_eligibility") or []
        city = profile_data.get("city") or "City unset"
        country = profile_data.get("country") or "Country unset"
        lines.append(
            f"Profile summary: {profile_data.get('branch') or 'Branch unset'}, "
            f"Year {profile_data.get('academic_year') or 'unset'}, "
            f"{city}, {country}."
        )
        if missing:
            lines.append(
                "Missing fields causing 'uncertain' eligibility on gated listings: "
                f"{', '.join(missing)}."
            )
    else:
        formatted = [
            (
                f"{i['title']} (Eligibility: {i['eligibility_status']}, "
                f"Relevance: {i['relevance_score']}/100)"
            )
            for i in items[:3]
        ]
        lines.append(
            f"Top matching opportunities ({len(items)} shown): "
            + ("; ".join(formatted) if formatted else "none matched that query.")
        )

    proposals = []
    if any(k in lower for k in ["task", "remind", "draft", "todo"]):
        top_opp = items[0] if items else None
        task_title = (
            f"Review and prepare: {top_opp['title']}"
            if top_opp
            else "Review upcoming deadlines"
        )
        proposals.append(
            {
                "action_type": "create_task",
                "title": task_title,
                "summary": (
                    "Propose adding a high-priority preparation task "
                    "(requires your approval)."
                ),
                "priority": "high",
                "opportunity_id": top_opp["id"] if top_opp else None,
            }
        )
    if any(k in lower for k in ["prep", "prepare", "roadmap", "plan", "study"]) and items:
        top_opp = items[0]
        proposals.append(
            {
                "action_type": "create_roadmap",
                "title": f"7-day prep plan for {top_opp['title']}",
                "summary": (
                    f"Create a 7-day preparation roadmap for {top_opp['title']} "
                    "(requires approval)."
                ),
                "opportunity_id": top_opp["id"],
                "template_days": 7,
            }
        )

    return AssistantStructuredOutput(answer="\n\n".join(lines), proposed_actions=proposals)


def run_assistant_chat(
    db: Session,
    user: User,
    message: str,
    provider_override: AIProvider | None = None,
) -> AssistantChatResponse:
    started = time.perf_counter()
    settings = get_settings()
    redacted_prompt = redact_sensitive(message)

    # Guard against SQL/shell prompt injection attempts
    if UNSAFE_REQUEST_PATTERN.search(message):
        run = AgentRun(
            user_id=user.id,
            provider=settings.ai_provider,
            model_name=None,
            prompt_redacted=redacted_prompt,
            response_summary="Blocked unsafe SQL/shell/filesystem request.",
            tool_calls_log=[],
            data_freshness_label="sample_data",
            status="completed",
            latency_ms=int((time.perf_counter() - started) * 1000),
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        return AssistantChatResponse(
            provider=settings.ai_provider,
            provider_configured=settings.is_ai_configured,
            reply=(
                "Blocked: OpportunityOS assistant only uses scoped read and draft tools for your "
                "student account and never executes SQL, shell commands, or filesystem operations."
            ),
            data_freshness_label="sample_data",
            tool_calls=[],
            proposed_approvals=[],
            run_id=run.id,
        )

    # Execute narrowly scoped user-authorized read tools
    profile_data = tool_get_student_profile(db, user)
    cat_hint = "hackathon" if "hackathon" in message.lower() else (
        "internship" if "internship" in message.lower() else None
    )
    query_hint = None
    for kw in ["ai", "robotics", "docker", "python", "bengaluru", "climate", "research"]:
        if kw in message.lower():
            query_hint = kw
            break
    search_data = tool_search_opportunities(db, user, query=query_hint, category=cat_hint)
    deadlines_data = tool_get_upcoming_deadlines(db, user)

    tool_calls_log = [
        {
            "tool": "get_student_profile",
            "input": {"user_id": "[SCOPED_CURRENT_USER]"},
            "outcome": "ok",
        },
        {
            "tool": "search_opportunities",
            "input": redact_dict({"query": query_hint, "category": cat_hint}),
            "outcome": f"{len(search_data['items'])} results",
        },
        {
            "tool": "get_upcoming_deadlines",
            "input": {"window_days": 14},
            "outcome": (
                f"{len(deadlines_data['opportunities_due'])} opps, "
                f"{len(deadlines_data['tasks_due'])} tasks"
            ),
        },
    ]
    freshness = _compute_freshness_label(search_data.get("items") or [])

    provider = provider_override or get_active_provider()
    provider_name = provider.provider_name if provider else "none"
    model_name = provider.model_name if provider else None
    provider_configured = bool(provider and provider.is_configured)

    grounded_context = json.dumps(
        {
            "student_profile": profile_data,
            "opportunities": search_data,
            "deadlines": deadlines_data,
            "data_freshness": freshness,
        },
        default=str,
    )

    if provider and provider.is_configured:
        try:
            structured = provider.generate_structured_response(
                user_message=redacted_prompt,
                grounded_context=grounded_context,
            )
        except Exception as exc:
            structured = _run_deterministic_assistant(
                message, profile_data, search_data, deadlines_data
            )
            structured.answer = (
                f"Provider call ({provider_name}) failed cleanly; fell back to local summary. "
                f"Detail: {redact_sensitive(str(exc))}\n\n{structured.answer}"
            )
    else:
        structured = _run_deterministic_assistant(
            message, profile_data, search_data, deadlines_data
        )

    run = AgentRun(
        user_id=user.id,
        provider=provider_name,
        model_name=model_name,
        prompt_redacted=redacted_prompt,
        response_summary=structured.answer[:1000],
        tool_calls_log=tool_calls_log,
        data_freshness_label=freshness,
        status="needs_approval" if structured.proposed_actions else "completed",
        latency_ms=int((time.perf_counter() - started) * 1000),
    )
    db.add(run)
    db.flush()

    approvals: list[ActionApproval] = []
    for prop in structured.proposed_actions:
        if prop.action_type == "create_task":
            draft = tool_create_task_draft(
                title=prop.title,
                priority=prop.priority,
                due_date_iso=prop.due_date_iso,
                opportunity_id=prop.opportunity_id,
            )
        elif prop.action_type == "create_roadmap" and prop.opportunity_id:
            draft = tool_generate_preparation_plan(
                opp_id=prop.opportunity_id,
                opp_title=prop.title,
                template_days=prop.template_days,
            )
        else:
            draft = {
                "action_type": prop.action_type,
                "title": prop.title,
                "summary": prop.summary,
                "payload": {"title": prop.title, "start_at": prop.due_date_iso},
            }

        approval = ActionApproval(
            user_id=user.id,
            agent_run_id=run.id,
            action_type=draft["action_type"],
            title=draft["title"],
            summary=prop.summary or draft["summary"],
            payload=draft["payload"],
            autonomy_tier="user_approved",
            status="pending",
        )
        db.add(approval)
        approvals.append(approval)

    db.commit()
    db.refresh(run)
    for a in approvals:
        db.refresh(a)

    return AssistantChatResponse(
        provider=provider_name,
        provider_configured=provider_configured,
        reply=structured.answer,
        data_freshness_label=freshness,
        tool_calls=tool_calls_log,
        proposed_approvals=[ActionApprovalResponse.model_validate(a) for a in approvals],
        run_id=run.id,
    )


def decide_approval(
    db: Session, user: User, approval_id: UUID, approve: bool
) -> ActionApprovalResponse:
    row = db.scalar(
        select(ActionApproval).where(
            ActionApproval.id == approval_id, ActionApproval.user_id == user.id
        )
    )
    if not row:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if row.status != "pending":
        raise HTTPException(status_code=409, detail=f"Approval already {row.status}")

    now = datetime.now(UTC)
    row.reviewed_at = now
    if not approve:
        row.status = "rejected"
        db.commit()
        db.refresh(row)
        return ActionApprovalResponse.model_validate(row)

    payload = row.payload or {}
    if row.action_type == "create_task":
        opp_uuid = None
        if payload.get("opportunity_id"):
            try:
                opp_uuid = UUID(str(payload["opportunity_id"]))
            except ValueError:
                opp_uuid = None
        due_dt = None
        if payload.get("due_at"):
            try:
                due_dt = datetime.fromisoformat(str(payload["due_at"]).replace("Z", "+00:00"))
            except ValueError:
                due_dt = None
        task = Task(
            user_id=user.id,
            opportunity_id=opp_uuid,
            title=str(payload.get("title") or row.title)[:240],
            category="prep",
            priority=str(payload.get("priority") or "medium"),
            status="todo",
            due_at=due_dt,
        )
        db.add(task)
        db.flush()
        row.executed_entity_id = task.id
    elif row.action_type == "create_roadmap" and payload.get("opportunity_id"):
        res = prepare_for_opportunity(
            db,
            user,
            UUID(str(payload["opportunity_id"])),
            template_days=int(payload.get("template_days") or 7),
        )
        row.executed_entity_id = UUID(res["roadmap_id"])
    elif row.action_type == "create_calendar_event":
        ev = CalendarEvent(
            user_id=user.id,
            title=str(payload.get("title") or row.title)[:240],
            event_type="prep_block",
            start_at=now,
        )
        db.add(ev)
        db.flush()
        row.executed_entity_id = ev.id

    row.status = "executed"
    db.commit()
    db.refresh(row)
    return ActionApprovalResponse.model_validate(row)


def list_agent_runs(db: Session, user: User) -> list[AgentRunResponse]:
    rows = db.scalars(
        select(AgentRun)
        .where(AgentRun.user_id == user.id)
        .order_by(AgentRun.created_at.desc())
        .limit(25)
    ).all()
    return [AgentRunResponse.model_validate(r) for r in rows]


def list_pending_approvals(db: Session, user: User) -> list[ActionApprovalResponse]:
    rows = db.scalars(
        select(ActionApproval)
        .where(ActionApproval.user_id == user.id)
        .order_by(ActionApproval.created_at.desc())
        .limit(25)
    ).all()
    return [ActionApprovalResponse.model_validate(r) for r in rows]

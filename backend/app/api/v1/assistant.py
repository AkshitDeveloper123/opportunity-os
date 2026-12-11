from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.models.entities import User
from app.schemas.productivity import (
    ActionApprovalResponse,
    AgentRunResponse,
    AssistantChatRequest,
    AssistantChatResponse,
)
from app.services.ai.agent_service import (
    decide_approval,
    list_agent_runs,
    list_pending_approvals,
    run_assistant_chat,
)

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
@limiter.limit("30/minute")
def assistant_chat(
    request: Request,
    payload: AssistantChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return run_assistant_chat(db, current_user, payload.message)


@router.get("/runs", response_model=list[AgentRunResponse])
def get_runs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_agent_runs(db, current_user)


@router.get("/approvals", response_model=list[ActionApprovalResponse])
def get_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_pending_approvals(db, current_user)


@router.post("/approvals/{approval_id}/approve", response_model=ActionApprovalResponse)
def approve_action(
    approval_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return decide_approval(db, current_user, approval_id, approve=True)


@router.post("/approvals/{approval_id}/reject", response_model=ActionApprovalResponse)
def reject_action(
    approval_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return decide_approval(db, current_user, approval_id, approve=False)

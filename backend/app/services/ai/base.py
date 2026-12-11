from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, Field


class ProposedActionSchema(BaseModel):
    action_type: Literal["create_task", "create_roadmap", "create_calendar_event"]
    title: str = Field(min_length=2, max_length=200)
    summary: str = Field(min_length=4, max_length=400)
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    due_date_iso: str | None = None
    opportunity_id: str | None = None
    template_days: Literal[3, 7, 30] = 7


class AssistantStructuredOutput(BaseModel):
    answer: str = Field(min_length=1, max_length=3000)
    proposed_actions: list[ProposedActionSchema] = Field(default_factory=list, max_length=3)


class AIProvider(ABC):
    provider_name: str
    model_name: str | None
    is_configured: bool

    @abstractmethod
    def generate_structured_response(
        self,
        *,
        user_message: str,
        grounded_context: str,
    ) -> AssistantStructuredOutput:
        """Generate a validated structured response strictly grounded in supplied context."""

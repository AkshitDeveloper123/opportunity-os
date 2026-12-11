from openai import OpenAI

from app.core.config import get_settings
from app.services.ai.base import AIProvider, AssistantStructuredOutput


class OpenAIProvider(AIProvider):
    """Official OpenAI SDK adapter using Responses API Structured Outputs (`responses.parse`)."""

    provider_name = "openai"

    def __init__(self, api_key: str | None = None, model_name: str | None = None):
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.openai_api_key
        self.model_name = model_name or settings.openai_model
        self.is_configured = bool(self.api_key)

    def generate_structured_response(
        self,
        *,
        user_message: str,
        grounded_context: str,
    ) -> AssistantStructuredOutput:
        if not self.is_configured:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        client = OpenAI(api_key=self.api_key, timeout=25.0)
        response = client.responses.parse(
            model=self.model_name,
            input=[
                {
                    "role": "system",
                    "content": (
                        "You are the OpportunityOS student assistant. Answer strictly from the "
                        "provided user/opportunity context. Never invent dates, URLs, or claim "
                        "unknown eligibility is eligible. Propose task/roadmap drafts only when "
                        "helpful; do not claim actions have already executed."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Grounded Context:\n{grounded_context}\n\n"
                        f"Student Query: {user_message}"
                    ),
                },
            ],
            text_format=AssistantStructuredOutput,
        )
        parsed = response.output_parsed
        if not parsed:
            raise RuntimeError("Model returned empty structured payload")
        return AssistantStructuredOutput.model_validate(parsed)

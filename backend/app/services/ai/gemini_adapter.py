from google import genai
from google.genai import types

from app.core.config import get_settings
from app.services.ai.base import AIProvider, AssistantStructuredOutput


class GeminiProvider(AIProvider):
    """Official Google GenAI SDK adapter (`google-genai`) with Pydantic schema output."""

    provider_name = "gemini"

    def __init__(self, api_key: str | None = None, model_name: str | None = None):
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.gemini_api_key
        self.model_name = model_name or settings.gemini_model
        self.is_configured = bool(self.api_key)

    def generate_structured_response(
        self,
        *,
        user_message: str,
        grounded_context: str,
    ) -> AssistantStructuredOutput:
        if not self.is_configured:
            raise RuntimeError("GEMINI_API_KEY is not configured")

        client = genai.Client(api_key=self.api_key)
        prompt = (
            "You are the OpportunityOS student assistant. Answer strictly from the grounded "
            "context below. Never invent URLs, dates, or claim missing eligibility rules are "
            "eligible. Only propose task/roadmap drafts when helpful.\n\n"
            f"Grounded Context:\n{grounded_context}\n\nStudent Query: {user_message}"
        )
        response = client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AssistantStructuredOutput,
            ),
        )
        if response.parsed is not None:
            return AssistantStructuredOutput.model_validate(response.parsed)
        return AssistantStructuredOutput.model_validate_json(response.text or "{}")

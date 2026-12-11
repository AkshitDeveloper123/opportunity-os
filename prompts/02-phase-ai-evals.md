# Next Phase Prompt: AI Assistant Evaluation Suite & Inbox Extraction
Review `AGENTS.md` and `backend/app/services/ai/`.
Task: Expand `backend/tests/test_ai_assistant.py` with golden evaluation cases for multi-turn eligibility reasoning, Gemini (`google-genai`) and OpenAI (`responses.parse`) mocked schema responses, and optional AI-assisted extraction inside `calendar_inbox_service.py` when `AI_PROVIDER != "none"`. Ensure `AI_PROVIDER=none` tests continue passing unchanged.

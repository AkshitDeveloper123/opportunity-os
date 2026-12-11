from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or root/backend .env."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "OpportunityOS"
    log_level: str = "INFO"
    frontend_url: str = "http://localhost:3000"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    session_secret: str = "dev-only-insecure-change-me-in-env-32bytes-minimum"
    session_cookie_name: str = "opportunityos_session"
    session_ttl_hours: int = 72
    session_cookie_secure: bool = False

    database_url: str = "sqlite:///./data/opportunityos.db"
    redis_url: str = ""

    hackalendar_enabled: bool = True
    hackalendar_api_url: str = "https://hackalendar.com/api/events"
    brabble_api_key: str = ""
    brabble_api_url: str = "https://brabble.ai/api/listings"

    ai_provider: Literal["none", "openai", "gemini"] = "none"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    google_client_id: str = ""
    google_client_secret: str = ""
    microsoft_client_id: str = ""
    microsoft_client_secret: str = ""

    demo_student_password: str = "StudentDemo!2026"
    demo_admin_password: str = "AdminDemo!2026"

    @field_validator("ai_provider", mode="before")
    @classmethod
    def normalize_ai_provider(cls, value: str | None) -> str:
        if not value:
            return "none"
        return str(value).strip().lower()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def is_email_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_from)

    @property
    def is_ai_configured(self) -> bool:
        if self.ai_provider == "openai":
            return bool(self.openai_api_key)
        if self.ai_provider == "gemini":
            return bool(self.gemini_api_key)
        return False

    def ensure_sqlite_dir(self) -> None:
        if self.database_url.startswith("sqlite:///"):
            raw_path = self.database_url.removeprefix("sqlite:///")
            if raw_path and raw_path != ":memory:":
                Path(raw_path).parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_sqlite_dir()
    return settings

import hashlib
import json
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class NormalizedOpportunity(BaseModel):
    external_id: str
    source_key: str
    source_platform: str
    title: str
    summary: str
    description: str
    category: str = "hackathon"
    organiser: str
    organiser_type: str | None = None
    mode: str = "online"
    country: str | None = None
    country_code: str | None = None
    state: str | None = None
    city: str | None = None
    venue: str | None = None
    application_open_at: datetime | None = None
    application_deadline_at: datetime | None = None
    event_start_at: datetime | None = None
    event_end_at: datetime | None = None
    timezone: str | None = None
    is_date_only: bool = False
    temporal_precision: dict[str, Any] | None = None
    is_free: bool | None = None
    fee_amount: str | None = None
    stipend_text: str | None = None
    stipend_inr: int | None = None
    prize_text: str | None = None
    prize_inr: int | None = None
    team_size_min: int | None = None
    team_size_max: int | None = None
    beginner_friendly: bool | None = None
    official_source_url: str | None = None
    registration_url: str | None = None
    is_picked: bool = False
    last_checked_at: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    open_to_all_countries: bool | None = None
    eligible_countries: list[str] | None = None
    source_eligibility_text: str | None = None
    raw_payload: dict[str, Any] = Field(default_factory=dict)

    @property
    def raw_record_hash(self) -> str:
        return hashlib.sha256(
            json.dumps(self.raw_payload, default=str, sort_keys=True).encode("utf-8")
        ).hexdigest()

    @property
    def dedup_fingerprint(self) -> str:
        date_key = (
            self.event_start_at.date().isoformat()
            if self.event_start_at
            else (
                self.application_deadline_at.date().isoformat()
                if self.application_deadline_at
                else "nodate"
            )
        )
        canonical = "|".join(
            [
                self.title.strip().lower(),
                self.organiser.strip().lower(),
                date_key,
            ]
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


class ConnectorResult(BaseModel):
    records: list[NormalizedOpportunity] = Field(default_factory=list)
    rate_limit_info: str | None = None


class BaseConnector(ABC):
    source_key: str

    @abstractmethod
    def fetch_records(self) -> ConnectorResult:
        """Fetch and normalize upcoming records from the external source."""

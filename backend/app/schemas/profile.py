from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class SkillResponse(BaseModel):
    id: UUID
    slug: str
    name: str
    category: str

    model_config = {"from_attributes": True}


class UserSkillResponse(BaseModel):
    id: UUID
    skill_id: UUID
    slug: str
    name: str
    category: str
    proficiency: str
    evidence_note: str | None = None


class UserSkillInput(BaseModel):
    skill_name: str = Field(min_length=1, max_length=100)
    category: str = Field(default="general", max_length=64)
    proficiency: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    evidence_note: str | None = Field(default=None, max_length=500)


class StudentProfileResponse(BaseModel):
    id: UUID
    user_id: UUID
    avatar_url: str | None = None
    country: str | None = None
    state: str | None = None
    city: str | None = None
    nationality: str | None = None
    college: str | None = None
    branch: str | None = None
    degree: str | None = None
    academic_year: int | None = None
    semester: int | None = None
    age: int | None = None
    age_band: str | None = None
    interests: list[str] = Field(default_factory=list)
    career_goals: str | None = None
    weekly_availability_hours: int | None = None
    bio: str | None = None
    onboarding_completed: bool = False
    updated_at: datetime

    model_config = {"from_attributes": True}


class StudentProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    avatar_url: str | None = Field(default=None, max_length=512)
    country: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    nationality: str | None = Field(default=None, max_length=100)
    college: str | None = Field(default=None, max_length=200)
    branch: str | None = Field(default=None, max_length=80)
    degree: str | None = Field(default=None, max_length=80)
    academic_year: int | None = Field(default=None, ge=1, le=6)
    semester: int | None = Field(default=None, ge=1, le=12)
    age: int | None = Field(default=None, ge=14, le=80)
    age_band: str | None = Field(default=None, max_length=32)
    interests: list[str] | None = None
    career_goals: str | None = Field(default=None, max_length=1500)
    weekly_availability_hours: int | None = Field(default=None, ge=1, le=80)
    bio: str | None = Field(default=None, max_length=1500)
    onboarding_completed: bool | None = None

    @field_validator("interests")
    @classmethod
    def clean_interests(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return [item.strip() for item in value if item and item.strip()][:25]


class UserPreferenceResponse(BaseModel):
    id: UUID
    user_id: UUID
    preferred_categories: list[str] = Field(default_factory=list)
    preferred_modes: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    preferred_radius_km: int | None = None
    free_only: bool | None = None
    min_stipend_inr: int | None = None
    notification_categories: list[str] = Field(default_factory=list)
    notification_frequency: str = "daily"
    digest_enabled: bool = True
    email_notifications_enabled: bool = False
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    timezone: str = "Asia/Kolkata"

    model_config = {"from_attributes": True}


class UserPreferenceUpdate(BaseModel):
    preferred_categories: list[str] | None = None
    preferred_modes: list[str] | None = None
    preferred_locations: list[str] | None = None
    preferred_radius_km: int | None = Field(default=None, ge=1, le=5000)
    free_only: bool | None = None
    min_stipend_inr: int | None = Field(default=None, ge=0, le=1000000)
    notification_categories: list[str] | None = None
    notification_frequency: Literal["realtime", "daily", "weekly"] | None = None
    digest_enabled: bool | None = None
    email_notifications_enabled: bool | None = None
    quiet_hours_start: str | None = Field(default=None, max_length=8)
    quiet_hours_end: str | None = Field(default=None, max_length=8)
    timezone: str | None = Field(default=None, max_length=64)


class MissingProfileField(BaseModel):
    field: str
    label: str
    impact: str


class ProfileBundleResponse(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    role: str
    profile: StudentProfileResponse
    preferences: UserPreferenceResponse
    skills: list[UserSkillResponse]
    missing_for_eligibility: list[MissingProfileField]
    completion_percent: int

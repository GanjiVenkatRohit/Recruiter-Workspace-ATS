import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.extraction.normalizer import (
    ExtractedEducation,
    ExtractedExperience,
    ExtractedProject,
)


class CandidateSummaryResponse(BaseModel):
    """Compact candidate summary embedded in application responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: EmailStr
    phone: str | None
    location: str | None
    total_experience_years: float | None
    skills: list[str] = Field(default_factory=list)


class CandidateApplicationLinkResponse(BaseModel):
    """Lightweight application summary shown inside a candidate profile."""

    application_id: uuid.UUID
    job_id: uuid.UUID
    job_title: str
    source: str
    status: str
    submitted_at: datetime


class CandidateProfileResponse(CandidateSummaryResponse):
    """Full candidate profile representation."""

    organization_id: uuid.UUID
    education: list[ExtractedEducation] = Field(default_factory=list)
    work_experience: list[ExtractedExperience] = Field(default_factory=list)
    projects: list[ExtractedProject] = Field(default_factory=list)
    applications: list[CandidateApplicationLinkResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class CandidateListResponse(BaseModel):
    """Paginated candidate directory list."""

    items: list[CandidateSummaryResponse]
    total: int
    page: int
    page_size: int


class CandidateUpdateRequest(BaseModel):
    """Recruiter correction payload for centralized candidate profile fields."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=40)
    location: str | None = Field(default=None, max_length=150)
    total_experience_years: float | None = Field(default=None, ge=0, le=60)
    skills: list[str] | None = None
    education: list[ExtractedEducation] | None = None
    work_experience: list[ExtractedExperience] | None = None
    projects: list[ExtractedProject] | None = None

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters")
        return cleaned

    @field_validator("skills")
    @classmethod
    def clean_skills(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return None
        cleaned = [item.strip() for item in values if item and item.strip()]
        return list(dict.fromkeys(cleaned))

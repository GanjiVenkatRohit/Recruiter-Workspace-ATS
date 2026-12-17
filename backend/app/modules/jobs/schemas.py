import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.modules.jobs.models import EmploymentType, JobStatus
from app.modules.jobs.sanitizer import extract_plain_text_length, sanitize_job_description


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _validate_and_sanitize_description(value: str) -> str:
    sanitized = sanitize_job_description(value)
    if extract_plain_text_length(sanitized) < 10:
        raise ValueError("Job description must contain at least 10 characters of text")
    return sanitized


class JobCreateRequest(BaseModel):
    """Payload for creating a new job opening."""

    title: str = Field(..., min_length=2, max_length=200)
    department: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=150)
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    description: str = Field(..., min_length=10)
    min_experience_years: int | None = Field(default=None, ge=0, le=60)
    max_experience_years: int | None = Field(default=None, ge=0, le=60)
    publish_immediately: bool = False

    @field_validator("title")
    @classmethod
    def strip_required_title(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Title cannot be blank")
        return cleaned

    @field_validator("description")
    @classmethod
    def sanitize_description(cls, value: str) -> str:
        return _validate_and_sanitize_description(value)

    @field_validator("department", "location")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @model_validator(mode="after")
    def validate_experience_range(self) -> "JobCreateRequest":
        if (
            self.min_experience_years is not None
            and self.max_experience_years is not None
            and self.min_experience_years > self.max_experience_years
        ):
            raise ValueError("Minimum experience cannot exceed maximum experience")
        return self


class JobUpdateRequest(BaseModel):
    """Partial update payload for an existing job."""

    title: str | None = Field(default=None, min_length=2, max_length=200)
    department: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=150)
    employment_type: EmploymentType | None = None
    description: str | None = Field(default=None, min_length=10)
    min_experience_years: int | None = Field(default=None, ge=0, le=60)
    max_experience_years: int | None = Field(default=None, ge=0, le=60)

    @field_validator("title")
    @classmethod
    def strip_title_if_provided(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Title cannot be blank")
        return cleaned

    @field_validator("description")
    @classmethod
    def sanitize_description_if_provided(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_and_sanitize_description(value)

    @field_validator("department", "location")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class JobResponse(BaseModel):
    """Recruiter-facing job representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_by_user_id: uuid.UUID
    title: str
    department: str | None
    location: str | None
    employment_type: str
    description: str
    min_experience_years: int | None
    max_experience_years: int | None
    status: JobStatus
    published_at: datetime | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class JobListResponse(BaseModel):
    """Paginated recruiter job list."""

    items: list[JobResponse]
    total: int
    page: int
    page_size: int


class PublicJobResponse(BaseModel):
    """Public candidate-facing job representation (excludes internal recruiter metadata)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    department: str | None
    location: str | None
    employment_type: str
    description: str
    min_experience_years: int | None
    max_experience_years: int | None
    published_at: datetime | None
    organization_name: str


class PublicJobListResponse(BaseModel):
    """Paginated public careers job list."""

    items: list[PublicJobResponse]
    total: int
    page: int
    page_size: int

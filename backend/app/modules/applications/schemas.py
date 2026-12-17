import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.modules.applications.models import ApplicationSource, ApplicationStatus
from app.modules.candidates.schemas import CandidateSummaryResponse
from app.modules.evaluation.schemas import EvaluationResultResponse
from app.modules.extraction.normalizer import (
    ExtractedEducation,
    ExtractedExperience,
    ExtractedProject,
    ExtractedResumeData,
)


def _clean_optional_str(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class ReviewedCandidateSubmissionBase(BaseModel):
    """Shared validated candidate submission payload after resume extraction review."""

    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=40)
    location: str | None = Field(default=None, max_length=150)
    total_experience_years: float | None = Field(default=None, ge=0, le=60)
    skills: list[str] = Field(default_factory=list)
    education: list[ExtractedEducation] = Field(default_factory=list)
    work_experience: list[ExtractedExperience] = Field(default_factory=list)
    projects: list[ExtractedProject] = Field(default_factory=list)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters")
        return cleaned

    @field_validator("phone", "location")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional_str(value)

    @field_validator("skills")
    @classmethod
    def clean_skills(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values if item and item.strip()]
        return list(dict.fromkeys(cleaned))


class PublicApplicationSubmitRequest(ReviewedCandidateSubmissionBase):
    """Public candidate application payload requiring explicit review confirmation."""

    resume_id: uuid.UUID
    confirmed: bool


class ManualApplicationCreateRequest(ReviewedCandidateSubmissionBase):
    """Recruiter manual application payload after reviewing extracted fields."""

    job_id: uuid.UUID
    resume_id: uuid.UUID | None = None
    confirmed: bool = True


class PublicApplicationConfirmationResponse(BaseModel):
    """Safe confirmation returned to the public candidate portal."""

    application_id: uuid.UUID
    reference_code: str
    job_id: uuid.UUID
    job_title: str
    status: ApplicationStatus
    submitted_at: datetime
    message: str


class RecruiterNoteResponse(BaseModel):
    """Recruiter note attached to an application."""

    id: uuid.UUID
    content: str
    author_name: str | None = None
    created_at: datetime


class CandidateActivityResponse(BaseModel):
    """Activity log entry on an application timeline."""

    id: uuid.UUID
    action: str
    details: str
    actor_name: str | None = None
    created_at: datetime


class ApplicationStatusUpdateRequest(BaseModel):
    """Payload to update an application's recruitment pipeline status."""

    status: ApplicationStatus


class RecruiterNoteCreateRequest(BaseModel):
    """Payload to add a recruiter note to an application."""

    content: str = Field(..., min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Note content cannot be empty")
        return cleaned


class ApplicationResponse(BaseModel):
    """Recruiter-facing application details."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    job_id: uuid.UUID
    job_title: str
    candidate_id: uuid.UUID
    candidate: CandidateSummaryResponse
    resume_id: uuid.UUID | None
    resume_filename: str | None = None
    source: ApplicationSource
    status: ApplicationStatus
    confirmed_data: dict
    submitted_at: datetime
    updated_at: datetime
    notes: list[RecruiterNoteResponse] = Field(default_factory=list)
    activities: list[CandidateActivityResponse] = Field(default_factory=list)
    latest_evaluation: EvaluationResultResponse | None = None


class ApplicationListResponse(BaseModel):
    """Paginated recruiter applications list."""

    items: list[ApplicationResponse]
    total: int
    page: int
    page_size: int


class BulkResumeUploadResultItem(BaseModel):
    """Per-file outcome for recruiter bulk resume upload."""

    filename: str
    status: Literal["application_created", "needs_review", "duplicate", "failed"]
    resume_id: uuid.UUID | None = None
    application_id: uuid.UUID | None = None
    extracted_data: ExtractedResumeData | None = None
    error: str | None = None


class BulkResumeUploadResponse(BaseModel):
    """Summary of a recruiter single or bulk resume upload batch."""

    job_id: uuid.UUID
    total_files: int
    created_count: int
    needs_review_count: int
    duplicate_count: int
    failed_count: int
    results: list[BulkResumeUploadResultItem]

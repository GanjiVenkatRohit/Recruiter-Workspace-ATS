import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.evaluation.models import CriterionStatus, EvaluationCategory


class PreferredSkillRule(BaseModel):
    """Weighted preferred skill criterion."""

    skill: str = Field(..., min_length=1, max_length=80)
    weight: float = Field(default=1.0, gt=0.0, le=100.0)

    @field_validator("skill")
    @classmethod
    def clean_skill(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Skill name cannot be blank")
        return cleaned


class EvaluationRulesUpsertRequest(BaseModel):
    """Request payload to create a new active evaluation rule version for a job."""

    min_experience_years: float | None = Field(default=None, ge=0.0, le=60.0)
    mandatory_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[PreferredSkillRule] = Field(default_factory=list)
    required_education_keywords: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    shortlist_score_threshold: float = Field(default=60.0, ge=0.0, le=100.0)

    @field_validator("mandatory_skills", "required_education_keywords", "preferred_locations")
    @classmethod
    def clean_string_list(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values if item and item.strip()]
        return list(dict.fromkeys(cleaned))


class EvaluationRuleVersionResponse(BaseModel):
    """Evaluation rule version configuration."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID | None = None
    job_id: uuid.UUID
    version_number: int = 0
    min_experience_years: float | None = None
    mandatory_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[PreferredSkillRule] = Field(default_factory=list)
    required_education_keywords: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    shortlist_score_threshold: float = 60.0
    is_active: bool = True
    created_at: datetime | None = None


class EvaluationDetailResponse(BaseModel):
    """Criterion-level evaluation explanation."""

    model_config = ConfigDict(from_attributes=True)

    criterion_key: str
    criterion_label: str
    is_mandatory: bool
    status: CriterionStatus
    score: float
    max_score: float
    explanation: str


class EvaluationResultResponse(BaseModel):
    """Explainable evaluation result for an application."""

    id: uuid.UUID
    application_id: uuid.UUID
    candidate_id: uuid.UUID | None = None
    candidate_name: str | None = None
    candidate_email: str | None = None
    rule_version_id: uuid.UUID
    rule_version_number: int | None = None
    overall_score: float
    preferred_skills_score: float
    category: EvaluationCategory
    effective_category: EvaluationCategory
    summary_reason: str
    is_overridden: bool
    override_category: EvaluationCategory | None = None
    override_reason: str | None = None
    overridden_at: datetime | None = None
    evaluated_at: datetime
    details: list[EvaluationDetailResponse] = Field(default_factory=list)


class EvaluationOverrideRequest(BaseModel):
    """Recruiter override payload requiring an explicit reason."""

    category: EvaluationCategory
    reason: str = Field(..., min_length=3, max_length=1000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Override reason must be at least 3 characters")
        return cleaned


class BulkEvaluationRunResponse(BaseModel):
    """Summary returned after evaluating all applications for a job."""

    job_id: uuid.UUID
    rule_version_id: uuid.UUID
    rule_version_number: int
    evaluated_count: int
    shortlisted_count: int
    needs_review_count: int
    not_matched_count: int
    results: list[EvaluationResultResponse]

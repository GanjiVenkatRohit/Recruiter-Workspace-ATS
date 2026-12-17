import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import require_recruiter
from app.modules.candidates.repository import CandidateRepository
from app.modules.candidates.schemas import (
    CandidateApplicationLinkResponse,
    CandidateListResponse,
    CandidateProfileResponse,
    CandidateSummaryResponse,
    CandidateUpdateRequest,
)
from app.modules.users.models import User
from app.shared.exceptions import NotFoundError

router = APIRouter(prefix="/candidates", tags=["Candidates (Recruiter)"])


def _to_profile_response(candidate) -> CandidateProfileResponse:
    app_links = [
        CandidateApplicationLinkResponse(
            application_id=app.id,
            job_id=app.job_id,
            job_title=app.job.title if app.job else "Job",
            source=app.source,
            status=app.status,
            submitted_at=app.submitted_at,
        )
        for app in sorted(candidate.applications, key=lambda a: a.submitted_at, reverse=True)
    ]
    return CandidateProfileResponse(
        id=candidate.id,
        organization_id=candidate.organization_id,
        full_name=candidate.full_name,
        email=candidate.email,
        phone=candidate.phone,
        location=candidate.location,
        total_experience_years=candidate.total_experience_years,
        skills=candidate.skills or [],
        education=candidate.education or [],
        work_experience=candidate.work_experience or [],
        projects=candidate.projects or [],
        applications=app_links,
        created_at=candidate.created_at,
        updated_at=candidate.updated_at,
    )


@router.get("", response_model=CandidateListResponse)
def list_candidates(
    search: str | None = Query(default=None, max_length=150),
    skill: str | None = Query(default=None, max_length=100),
    sort_by: str = Query(default="updated_at", pattern="^(updated_at|name|experience)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> CandidateListResponse:
    """List centralized candidate profiles for the recruiter's organization."""
    items, total = CandidateRepository(db).list_for_org(
        organization_id=current_user.organization_id,
        search=search,
        skill=skill,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
    return CandidateListResponse(
        items=[CandidateSummaryResponse.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{candidate_id}", response_model=CandidateProfileResponse)
def get_candidate(
    candidate_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> CandidateProfileResponse:
    """Retrieve a candidate profile with linked job applications."""
    candidate = CandidateRepository(db).get_by_id_for_org(
        candidate_id,
        current_user.organization_id,
    )
    if candidate is None:
        raise NotFoundError("Candidate not found")
    return _to_profile_response(candidate)


@router.patch("/{candidate_id}", response_model=CandidateProfileResponse)
def update_candidate(
    candidate_id: uuid.UUID,
    payload: CandidateUpdateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> CandidateProfileResponse:
    """Allow recruiters to correct centralized candidate profile details."""
    repo = CandidateRepository(db)
    candidate = repo.get_by_id_for_org(candidate_id, current_user.organization_id)
    if candidate is None:
        raise NotFoundError("Candidate not found")

    updates = payload.model_dump(exclude_unset=True, mode="json")
    for field, value in updates.items():
        if field in {"phone", "location"} and isinstance(value, str):
            value = value.strip() or None
        setattr(candidate, field, value)

    repo.save(candidate)
    db.commit()
    reloaded = repo.get_by_id_for_org(candidate_id, current_user.organization_id)
    return _to_profile_response(reloaded or candidate)

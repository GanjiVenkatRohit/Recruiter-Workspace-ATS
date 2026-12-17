import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import require_recruiter
from app.modules.jobs.models import EmploymentType, JobStatus
from app.modules.jobs.schemas import (
    JobCreateRequest,
    JobListResponse,
    JobResponse,
    JobUpdateRequest,
    PublicJobListResponse,
    PublicJobResponse,
)
from app.modules.jobs.service import JobService
from app.modules.users.models import User

recruiter_router = APIRouter(prefix="/jobs", tags=["Jobs (Recruiter)"])
public_router = APIRouter(prefix="/public/jobs", tags=["Public Careers"])


@recruiter_router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobResponse:
    """Create a new job opening (draft by default, or published immediately)."""
    job = JobService(db).create_job(current_user, payload)
    return JobResponse.model_validate(job)


@recruiter_router.get("", response_model=JobListResponse)
def list_recruiter_jobs(
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=150),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobListResponse:
    """List jobs belonging to the authenticated recruiter's organization."""
    items, total = JobService(db).list_recruiter_jobs(
        current_user,
        status=status_filter,
        search=search,
        page=page,
        page_size=page_size,
    )
    return JobListResponse(
        items=[JobResponse.model_validate(job) for job in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@recruiter_router.get("/{job_id}", response_model=JobResponse)
def get_recruiter_job(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobResponse:
    """Retrieve a single job belonging to the recruiter's organization."""
    job = JobService(db).get_recruiter_job(current_user, job_id)
    return JobResponse.model_validate(job)


@recruiter_router.patch("/{job_id}", response_model=JobResponse)
def update_job(
    job_id: uuid.UUID,
    payload: JobUpdateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobResponse:
    """Update editable fields on a draft, published, or closed job."""
    job = JobService(db).update_job(current_user, job_id, payload)
    return JobResponse.model_validate(job)


@recruiter_router.post("/{job_id}/publish", response_model=JobResponse)
def publish_job(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobResponse:
    """Publish a draft or closed job so it appears on the public careers portal."""
    job = JobService(db).publish_job(current_user, job_id)
    return JobResponse.model_validate(job)


@recruiter_router.post("/{job_id}/close", response_model=JobResponse)
def close_job(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobResponse:
    """Close a job so it no longer appears publicly or accepts applications."""
    job = JobService(db).close_job(current_user, job_id)
    return JobResponse.model_validate(job)


@recruiter_router.post("/{job_id}/archive", response_model=JobResponse)
def archive_job(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobResponse:
    """Archive a job permanently from active workflows."""
    job = JobService(db).archive_job(current_user, job_id)
    return JobResponse.model_validate(job)


@public_router.get("", response_model=PublicJobListResponse)
def list_public_jobs(
    search: str | None = Query(default=None, max_length=150),
    department: str | None = Query(default=None, max_length=120),
    location: str | None = Query(default=None, max_length=150),
    employment_type: EmploymentType | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> PublicJobListResponse:
    """Public endpoint returning only published job openings."""
    items, total = JobService(db).list_public_jobs(
        search=search,
        department=department,
        location=location,
        employment_type=employment_type,
        page=page,
        page_size=page_size,
    )
    return PublicJobListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@public_router.get("/{job_id}", response_model=PublicJobResponse)
def get_public_job(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> PublicJobResponse:
    """Public endpoint returning details for a single published job."""
    return JobService(db).get_public_job(job_id)

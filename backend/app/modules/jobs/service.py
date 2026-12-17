import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.modules.audit.service import AuditService
from app.modules.jobs.models import Job, JobStatus
from app.modules.jobs.repository import JobRepository
from app.modules.jobs.schemas import JobCreateRequest, JobUpdateRequest, PublicJobResponse
from app.modules.users.models import User
from app.shared.exceptions import AppError, ConflictError, NotFoundError


def _to_public_job(job: Job) -> PublicJobResponse:
    return PublicJobResponse(
        id=job.id,
        title=job.title,
        department=job.department,
        location=job.location,
        employment_type=job.employment_type,
        description=job.description,
        min_experience_years=job.min_experience_years,
        max_experience_years=job.max_experience_years,
        published_at=job.published_at,
        organization_name=job.organization.name if job.organization else "Company",
    )


class JobService:
    """Business workflows for recruiter job management and public careers listings."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.jobs = JobRepository(db)

    def create_job(self, current_user: User, payload: JobCreateRequest) -> Job:
        now = datetime.now(timezone.utc)
        initial_status = JobStatus.PUBLISHED if payload.publish_immediately else JobStatus.DRAFT
        job = Job(
            organization_id=current_user.organization_id,
            created_by_user_id=current_user.id,
            title=payload.title,
            department=payload.department,
            location=payload.location,
            employment_type=payload.employment_type,
            description=payload.description,
            min_experience_years=payload.min_experience_years,
            max_experience_years=payload.max_experience_years,
            status=initial_status,
            published_at=now if payload.publish_immediately else None,
        )
        self.jobs.create(job)
        AuditService(self.db).record(
            organization_id=current_user.organization_id,
            actor_user_id=current_user.id,
            action="job_published" if payload.publish_immediately else "job_created",
            resource_type="job",
            resource_id=job.id,
            summary=f"Created job '{job.title}' ({initial_status.value}).",
        )
        self.db.commit()
        self.db.refresh(job)
        return job

    def list_recruiter_jobs(
        self,
        current_user: User,
        *,
        status: JobStatus | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Job], int]:
        return self.jobs.list_for_org(
            organization_id=current_user.organization_id,
            status=status,
            search=search,
            page=page,
            page_size=page_size,
        )

    def get_recruiter_job(self, current_user: User, job_id: uuid.UUID) -> Job:
        job = self.jobs.get_by_id_for_org(job_id, current_user.organization_id)
        if job is None:
            raise NotFoundError("Job not found")
        return job

    def update_job(
        self,
        current_user: User,
        job_id: uuid.UUID,
        payload: JobUpdateRequest,
    ) -> Job:
        job = self.get_recruiter_job(current_user, job_id)
        if job.status == JobStatus.ARCHIVED:
            raise ConflictError("Archived jobs cannot be edited")

        updates = payload.model_dump(exclude_unset=True)
        new_min = updates.get("min_experience_years", job.min_experience_years)
        new_max = updates.get("max_experience_years", job.max_experience_years)
        if new_min is not None and new_max is not None and new_min > new_max:
            raise AppError(
                message="Minimum experience cannot exceed maximum experience",
                status_code=422,
                code="validation_error",
            )

        for field, value in updates.items():
            setattr(job, field, value)

        self.jobs.save(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def publish_job(self, current_user: User, job_id: uuid.UUID) -> Job:
        job = self.get_recruiter_job(current_user, job_id)
        if job.status == JobStatus.ARCHIVED:
            raise ConflictError("Archived jobs cannot be published")
        if job.status != JobStatus.PUBLISHED:
            job.status = JobStatus.PUBLISHED
            if job.published_at is None:
                job.published_at = datetime.now(timezone.utc)
            job.closed_at = None
            self.jobs.save(job)
            AuditService(self.db).record(
                organization_id=current_user.organization_id,
                actor_user_id=current_user.id,
                action="job_published",
                resource_type="job",
                resource_id=job.id,
                summary=f"Published job '{job.title}'.",
            )
            self.db.commit()
            self.db.refresh(job)
        return job

    def close_job(self, current_user: User, job_id: uuid.UUID) -> Job:
        job = self.get_recruiter_job(current_user, job_id)
        if job.status == JobStatus.ARCHIVED:
            raise ConflictError("Archived jobs cannot be closed")
        if job.status != JobStatus.CLOSED:
            job.status = JobStatus.CLOSED
            job.closed_at = datetime.now(timezone.utc)
            self.jobs.save(job)
            AuditService(self.db).record(
                organization_id=current_user.organization_id,
                actor_user_id=current_user.id,
                action="job_closed",
                resource_type="job",
                resource_id=job.id,
                summary=f"Closed job '{job.title}'.",
            )
            self.db.commit()
            self.db.refresh(job)
        return job

    def archive_job(self, current_user: User, job_id: uuid.UUID) -> Job:
        job = self.get_recruiter_job(current_user, job_id)
        if job.status != JobStatus.ARCHIVED:
            job.status = JobStatus.ARCHIVED
            if job.closed_at is None:
                job.closed_at = datetime.now(timezone.utc)
            self.jobs.save(job)
            AuditService(self.db).record(
                organization_id=current_user.organization_id,
                actor_user_id=current_user.id,
                action="job_archived",
                resource_type="job",
                resource_id=job.id,
                summary=f"Archived job '{job.title}'.",
            )
            self.db.commit()
            self.db.refresh(job)
        return job

    def list_public_jobs(
        self,
        *,
        search: str | None = None,
        department: str | None = None,
        location: str | None = None,
        employment_type: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[PublicJobResponse], int]:
        jobs, total = self.jobs.list_published(
            search=search,
            department=department,
            location=location,
            employment_type=employment_type,
            page=page,
            page_size=page_size,
        )
        return [_to_public_job(job) for job in jobs], total

    def get_public_job(self, job_id: uuid.UUID) -> PublicJobResponse:
        job = self.jobs.get_published_by_id(job_id)
        if job is None:
            raise NotFoundError("Job not found or no longer accepting applications")
        return _to_public_job(job)

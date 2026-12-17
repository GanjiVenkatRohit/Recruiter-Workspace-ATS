import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.jobs.models import Job, JobStatus


class JobRepository:
    """Data-access operations for recruiter and public jobs."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, job: Job) -> Job:
        self.db.add(job)
        self.db.flush()
        return job

    def save(self, job: Job) -> Job:
        self.db.add(job)
        self.db.flush()
        return job

    def get_by_id_for_org(self, job_id: uuid.UUID, organization_id: uuid.UUID) -> Job | None:
        stmt = select(Job).where(Job.id == job_id, Job.organization_id == organization_id)
        return self.db.scalar(stmt)

    def count_active_for_org(self, organization_id: uuid.UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(Job)
            .where(
                Job.organization_id == organization_id,
                Job.status == JobStatus.PUBLISHED,
            )
        )
        return int(self.db.scalar(stmt) or 0)

    def list_for_org(
        self,
        *,
        organization_id: uuid.UUID,
        status: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Job], int]:
        conditions = [Job.organization_id == organization_id]
        if status:
            conditions.append(Job.status == status)
        if search and search.strip():
            term = f"%{search.strip()}%"
            conditions.append(
                or_(
                    Job.title.ilike(term),
                    Job.department.ilike(term),
                    Job.location.ilike(term),
                )
            )

        total_stmt = select(func.count()).select_from(Job).where(*conditions)
        total = int(self.db.scalar(total_stmt) or 0)

        stmt = (
            select(Job)
            .where(*conditions)
            .order_by(Job.updated_at.desc(), Job.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

    def get_published_by_id(self, job_id: uuid.UUID) -> Job | None:
        stmt = (
            select(Job)
            .options(joinedload(Job.organization))
            .where(Job.id == job_id, Job.status == JobStatus.PUBLISHED)
        )
        return self.db.scalar(stmt)

    def list_published(
        self,
        *,
        search: str | None = None,
        department: str | None = None,
        location: str | None = None,
        employment_type: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Job], int]:
        conditions = [Job.status == JobStatus.PUBLISHED]
        if search and search.strip():
            term = f"%{search.strip()}%"
            conditions.append(
                or_(
                    Job.title.ilike(term),
                    Job.description.ilike(term),
                    Job.department.ilike(term),
                    Job.location.ilike(term),
                )
            )
        if department and department.strip():
            conditions.append(Job.department.ilike(f"%{department.strip()}%"))
        if location and location.strip():
            conditions.append(Job.location.ilike(f"%{location.strip()}%"))
        if employment_type and employment_type.strip():
            conditions.append(Job.employment_type == employment_type.strip())

        total_stmt = select(func.count()).select_from(Job).where(*conditions)
        total = int(self.db.scalar(total_stmt) or 0)

        stmt = (
            select(Job)
            .options(joinedload(Job.organization))
            .where(*conditions)
            .order_by(Job.published_at.desc(), Job.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

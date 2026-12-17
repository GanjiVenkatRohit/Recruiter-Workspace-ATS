import uuid

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.applications.models import (
    Application,
    ApplicationSource,
    CandidateActivity,
    RecruiterNote,
)
from app.modules.candidates.models import Candidate
from app.modules.jobs.models import Job


class ApplicationRepository:
    """Data-access operations for job applications."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, application: Application) -> Application:
        self.db.add(application)
        self.db.flush()
        return application

    def get_by_job_and_candidate(
        self,
        job_id: uuid.UUID,
        candidate_id: uuid.UUID,
    ) -> Application | None:
        stmt = select(Application).where(
            Application.job_id == job_id,
            Application.candidate_id == candidate_id,
        )
        return self.db.scalar(stmt)

    def get_by_id_for_org(
        self,
        application_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> Application | None:
        stmt = (
            select(Application)
            .options(
                joinedload(Application.candidate),
                joinedload(Application.job),
                joinedload(Application.resume),
                joinedload(Application.notes).joinedload(RecruiterNote.author),
                joinedload(Application.activities).joinedload(CandidateActivity.actor),
            )
            .where(
                Application.id == application_id,
                Application.organization_id == organization_id,
            )
        )
        return self.db.scalar(stmt)

    def list_for_org(
        self,
        *,
        organization_id: uuid.UUID,
        job_id: uuid.UUID | None = None,
        source: str | None = None,
        status: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Application], int]:
        conditions = [Application.organization_id == organization_id]
        if job_id is not None:
            conditions.append(Application.job_id == job_id)
        if source:
            conditions.append(Application.source == source)
        if status:
            conditions.append(Application.status == status)

        base_query = select(Application).join(Application.candidate).join(Application.job).where(*conditions)
        count_query = (
            select(func.count())
            .select_from(Application)
            .join(Application.candidate)
            .join(Application.job)
            .where(*conditions)
        )

        if search and search.strip():
            term = f"%{search.strip()}%"
            search_filter = or_(
                Candidate.full_name.ilike(term),
                Candidate.email.ilike(term),
                Job.title.ilike(term),
            )
            base_query = base_query.where(search_filter)
            count_query = count_query.where(search_filter)

        total = int(self.db.scalar(count_query) or 0)

        stmt = (
            base_query.options(
                joinedload(Application.candidate),
                joinedload(Application.job),
                joinedload(Application.resume),
            )
            .order_by(Application.submitted_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

    def get_dashboard_counts_for_org(self, organization_id: uuid.UUID) -> tuple[int, int, int]:
        stmt = select(
            func.count(Application.id),
            func.coalesce(
                func.sum(
                    case(
                        (Application.source == ApplicationSource.CANDIDATE_PORTAL, 1),
                        else_=0,
                    )
                ),
                0,
            ),
            func.coalesce(
                func.sum(
                    case(
                        (Application.source == ApplicationSource.RECRUITER_UPLOAD, 1),
                        else_=0,
                    )
                ),
                0,
            ),
        ).where(Application.organization_id == organization_id)
        row = self.db.execute(stmt).one()
        return int(row[0] or 0), int(row[1] or 0), int(row[2] or 0)

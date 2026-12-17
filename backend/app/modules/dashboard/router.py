import uuid
from collections import Counter

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.applications.models import Application, ApplicationSource
from app.modules.applications.repository import ApplicationRepository
from app.modules.audit.schemas import AuditLogResponse
from app.modules.audit.service import AuditService
from app.modules.auth.dependencies import require_recruiter
from app.modules.evaluation.models import EvaluationCategory
from app.modules.evaluation.repository import EvaluationRepository
from app.modules.jobs.repository import JobRepository
from app.modules.users.models import User
from app.shared.exceptions import NotFoundError

router = APIRouter(tags=["Dashboard & Analytics"])


class DashboardSummaryResponse(BaseModel):
    """Recruiter dashboard summary metrics and recent activity feed."""

    workspace_name: str
    recruiter_name: str
    active_jobs: int = 0
    total_applications: int = 0
    portal_applications: int = 0
    manual_uploads: int = 0
    shortlisted_candidates: int = 0
    needs_review_candidates: int = 0
    not_matched_candidates: int = 0
    recent_activities: list[AuditLogResponse] = Field(default_factory=list)


class JobAnalyticsResponse(BaseModel):
    """Per-job recruitment funnel and evaluation breakdown."""

    job_id: uuid.UUID
    job_title: str
    status: str
    total_applications: int
    portal_applications: int
    manual_uploads: int
    by_status: dict[str, int]
    by_evaluation_category: dict[str, int]


@router.get("/dashboard/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Return workspace-wide recruitment statistics and recent audit activities."""
    org_name = current_user.organization.name if current_user.organization else "Workspace"
    active_jobs = JobRepository(db).count_active_for_org(current_user.organization_id)
    total_apps, portal_apps, manual_apps = ApplicationRepository(
        db
    ).get_dashboard_counts_for_org(current_user.organization_id)
    shortlisted_count, needs_review_count, not_matched_count = EvaluationRepository(
        db
    ).count_effective_categories_for_org(current_user.organization_id)
    recent_activities, _ = AuditService(db).list_for_org(
        organization_id=current_user.organization_id,
        page=1,
        page_size=10,
    )
    return DashboardSummaryResponse(
        workspace_name=org_name,
        recruiter_name=current_user.full_name,
        active_jobs=active_jobs,
        total_applications=total_apps,
        portal_applications=portal_apps,
        manual_uploads=manual_apps,
        shortlisted_candidates=shortlisted_count,
        needs_review_candidates=needs_review_count,
        not_matched_candidates=not_matched_count,
        recent_activities=recent_activities,
    )


@router.get("/jobs/{job_id}/analytics", response_model=JobAnalyticsResponse)
def get_job_analytics(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> JobAnalyticsResponse:
    """Return source, pipeline stage, and evaluation category breakdown for a job."""
    job = JobRepository(db).get_by_id_for_org(job_id, current_user.organization_id)
    if job is None:
        raise NotFoundError("Job not found")

    apps = list(
        db.scalars(
            select(Application).where(
                Application.job_id == job.id,
                Application.organization_id == current_user.organization_id,
            )
        ).all()
    )
    eval_repo = EvaluationRepository(db)

    status_counts: Counter[str] = Counter()
    eval_counts: Counter[str] = Counter(
        {
            EvaluationCategory.SHORTLISTED: 0,
            EvaluationCategory.NEEDS_REVIEW: 0,
            EvaluationCategory.NOT_MATCHED: 0,
            "unevaluated": 0,
        }
    )
    portal_count = 0
    manual_count = 0

    for app in apps:
        status_counts[app.status] += 1
        if app.source == ApplicationSource.CANDIDATE_PORTAL:
            portal_count += 1
        elif app.source == ApplicationSource.RECRUITER_UPLOAD:
            manual_count += 1

        latest = eval_repo.get_latest_for_application(app.id)
        if latest is None:
            eval_counts["unevaluated"] += 1
        else:
            effective = (
                latest.override_category
                if latest.is_overridden and latest.override_category
                else latest.category
            )
            eval_counts[effective] += 1

    return JobAnalyticsResponse(
        job_id=job.id,
        job_title=job.title,
        status=job.status,
        total_applications=len(apps),
        portal_applications=portal_count,
        manual_uploads=manual_count,
        by_status=dict(status_counts),
        by_evaluation_category=dict(eval_counts),
    )

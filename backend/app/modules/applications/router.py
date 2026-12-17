import uuid

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.modules.applications.models import ApplicationSource, ApplicationStatus
from app.modules.applications.schemas import (
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationStatusUpdateRequest,
    BulkResumeUploadResponse,
    ManualApplicationCreateRequest,
    PublicApplicationConfirmationResponse,
    PublicApplicationSubmitRequest,
    RecruiterNoteCreateRequest,
)
from app.modules.applications.service import ApplicationService, to_application_response
from app.modules.auth.dependencies import SlidingWindowRateLimiter, require_recruiter
from app.modules.resumes.router import get_storage
from app.modules.users.models import User
from app.storage.base import ResumeStorage

public_router = APIRouter(prefix="/public/jobs", tags=["Public Careers"])
recruiter_router = APIRouter(tags=["Applications (Recruiter)"])

public_apply_rate_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60)


def rate_limit_public_apply(request: Request) -> None:
    """Rate limit public application submissions outside test mode."""
    settings = get_settings()
    if settings.app_env == "test":
        return
    client_host = request.client.host if request.client else "unknown"
    public_apply_rate_limiter.check(f"public_apply:{client_host}")


@public_router.post(
    "/{job_id}/applications",
    response_model=PublicApplicationConfirmationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_public_apply)],
)
def submit_public_application(
    job_id: uuid.UUID,
    payload: PublicApplicationSubmitRequest,
    db: Session = Depends(get_db),
) -> PublicApplicationConfirmationResponse:
    """Submit a confirmed candidate application for a published job."""
    return ApplicationService(db).submit_public_application(job_id, payload)


@recruiter_router.post(
    "/applications/manual",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_manual_application(
    payload: ManualApplicationCreateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Save a reviewed manually-uploaded candidate application."""
    application = ApplicationService(db).create_manual_application(current_user, payload)
    return to_application_response(application)


@recruiter_router.post(
    "/jobs/{job_id}/resumes",
    response_model=BulkResumeUploadResponse,
)
async def bulk_upload_job_resumes(
    job_id: uuid.UUID,
    files: list[UploadFile] = File(...),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
    storage: ResumeStorage = Depends(get_storage),
) -> BulkResumeUploadResponse:
    """Upload and process one or multiple resumes for a selected job."""
    file_payloads: list[tuple[str | None, str | None, bytes]] = []
    for upload in files:
        content = await upload.read()
        file_payloads.append((upload.filename, upload.content_type, content))

    return ApplicationService(db, storage).bulk_upload_resumes_for_job(
        current_user=current_user,
        job_id=job_id,
        files=file_payloads,
    )


@recruiter_router.get("/applications", response_model=ApplicationListResponse)
def list_applications(
    job_id: uuid.UUID | None = Query(default=None),
    source: ApplicationSource | None = Query(default=None),
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=150),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> ApplicationListResponse:
    """List applications belonging to the recruiter's organization."""
    items, total = ApplicationService(db).list_applications(
        current_user,
        job_id=job_id,
        source=source,
        status=status_filter,
        search=search,
        page=page,
        page_size=page_size,
    )
    return ApplicationListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@recruiter_router.get("/applications/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Get full details for a single organization-owned application."""
    return ApplicationService(db).get_application(current_user, application_id)


@recruiter_router.patch("/applications/{application_id}", response_model=ApplicationResponse)
def update_application_status(
    application_id: uuid.UUID,
    payload: ApplicationStatusUpdateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Update recruitment pipeline status for an application."""
    return ApplicationService(db).update_application_status(current_user, application_id, payload)


@recruiter_router.patch(
    "/applications/{application_id}/status",
    response_model=ApplicationResponse,
    include_in_schema=False,
)
def update_application_status_alias(
    application_id: uuid.UUID,
    payload: ApplicationStatusUpdateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Alias matching architecture.md status endpoint."""
    return ApplicationService(db).update_application_status(current_user, application_id, payload)


@recruiter_router.post(
    "/applications/{application_id}/notes",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_application_note(
    application_id: uuid.UUID,
    payload: RecruiterNoteCreateRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Attach a recruiter note to an application."""
    return ApplicationService(db).add_note(current_user, application_id, payload)

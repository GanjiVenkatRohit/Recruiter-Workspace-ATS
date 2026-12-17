import uuid

from sqlalchemy.orm import Session

from app.modules.applications.models import (
    Application,
    ApplicationSource,
    ApplicationStatus,
    CandidateActivity,
    RecruiterNote,
)
from app.modules.audit.service import AuditService
from app.modules.applications.repository import ApplicationRepository
from app.modules.applications.schemas import (
    ApplicationResponse,
    ApplicationStatusUpdateRequest,
    BulkResumeUploadResponse,
    BulkResumeUploadResultItem,
    CandidateActivityResponse,
    ManualApplicationCreateRequest,
    PublicApplicationConfirmationResponse,
    PublicApplicationSubmitRequest,
    RecruiterNoteCreateRequest,
    RecruiterNoteResponse,
    ReviewedCandidateSubmissionBase,
)
from app.modules.candidates.repository import CandidateRepository
from app.modules.candidates.schemas import CandidateSummaryResponse
from app.modules.evaluation.repository import EvaluationRepository
from app.modules.evaluation.service import to_evaluation_result_response
from app.modules.jobs.models import Job, JobStatus
from app.modules.jobs.repository import JobRepository
from app.modules.resumes.models import Resume, ResumeUploadSource
from app.modules.resumes.repository import ResumeRepository
from app.modules.resumes.service import ResumeService
from app.modules.users.models import User
from app.shared.exceptions import AppError, ConflictError, NotFoundError
from app.storage.base import ResumeStorage


def to_application_response(
    application: Application,
    latest_evaluation=None,
    include_timeline: bool = False,
) -> ApplicationResponse:
    """Serialize an Application ORM instance with embedded candidate, job, and optional timeline."""
    notes = (
        [
            RecruiterNoteResponse(
                id=n.id,
                content=n.content,
                author_name=n.author.full_name if n.author else "Recruiter",
                created_at=n.created_at,
            )
            for n in application.notes
        ]
        if include_timeline
        else []
    )
    activities = (
        [
            CandidateActivityResponse(
                id=a.id,
                action=a.action,
                details=a.details,
                actor_name=a.actor.full_name if a.actor else "System / Candidate",
                created_at=a.created_at,
            )
            for a in application.activities
        ]
        if include_timeline
        else []
    )
    return ApplicationResponse(
        id=application.id,
        organization_id=application.organization_id,
        job_id=application.job_id,
        job_title=application.job.title if application.job else "Unknown Job",
        candidate_id=application.candidate_id,
        candidate=CandidateSummaryResponse.model_validate(application.candidate),
        resume_id=application.resume_id,
        resume_filename=application.resume.original_filename if application.resume else None,
        source=application.source,
        status=application.status,
        confirmed_data=application.confirmed_data,
        submitted_at=application.submitted_at,
        updated_at=application.updated_at,
        notes=notes,
        activities=activities,
        latest_evaluation=(
            to_evaluation_result_response(latest_evaluation, application)
            if latest_evaluation is not None
            else None
        ),
    )


class ApplicationService:
    """Business workflows for candidate portal and recruiter manual applications."""

    def __init__(self, db: Session, storage: ResumeStorage | None = None) -> None:
        self.db = db
        self.storage = storage
        self.applications = ApplicationRepository(db)
        self.candidates = CandidateRepository(db)
        self.evaluations = EvaluationRepository(db)
        self.jobs = JobRepository(db)
        self.resumes = ResumeRepository(db)

    def _create_candidate_and_application(
        self,
        *,
        job: Job,
        resume: Resume | None,
        payload: ReviewedCandidateSubmissionBase,
        source: ApplicationSource,
        created_by_user_id: uuid.UUID | None,
    ) -> Application:
        confirmed_snapshot = payload.model_dump(mode="json")

        candidate = self.candidates.upsert_for_org(
            organization_id=job.organization_id,
            full_name=payload.full_name,
            email=str(payload.email),
            phone=payload.phone,
            location=payload.location,
            total_experience_years=payload.total_experience_years,
            skills=payload.skills,
            education=confirmed_snapshot["education"],
            work_experience=confirmed_snapshot["work_experience"],
            projects=confirmed_snapshot["projects"],
        )

        existing = self.applications.get_by_job_and_candidate(job.id, candidate.id)
        if existing is not None:
            raise ConflictError("An application for this candidate already exists for this job.")

        if resume is not None and resume.organization_id is None:
            resume.organization_id = job.organization_id
            self.db.add(resume)

        application = Application(
            organization_id=job.organization_id,
            job_id=job.id,
            candidate_id=candidate.id,
            resume_id=resume.id if resume else None,
            created_by_user_id=created_by_user_id,
            source=source,
            status=ApplicationStatus.APPLICATION_RECEIVED,
            confirmed_data=confirmed_snapshot,
        )
        self.applications.create(application)
        self.db.flush()
        self.db.add(
            CandidateActivity(
                organization_id=job.organization_id,
                application_id=application.id,
                actor_user_id=created_by_user_id,
                action="application_created",
                details=f"Application created via {source.value} for '{job.title}'.",
            )
        )
        self.db.commit()

        loaded = self.applications.get_by_id_for_org(application.id, job.organization_id)
        return loaded or application

    def submit_public_application(
        self,
        job_id: uuid.UUID,
        payload: PublicApplicationSubmitRequest,
    ) -> PublicApplicationConfirmationResponse:
        if not payload.confirmed:
            raise AppError(
                message="You must review and confirm your application details before submitting.",
                status_code=422,
                code="confirmation_required",
            )

        job = self.jobs.get_published_by_id(job_id)
        if job is None:
            raise NotFoundError("Job not found or no longer accepting applications")

        resume = self.resumes.get_by_id(payload.resume_id)
        if resume is None or resume.upload_source != ResumeUploadSource.CANDIDATE_PORTAL:
            raise NotFoundError("Uploaded resume not found. Please upload your resume again.")
        if resume.organization_id is not None and resume.organization_id != job.organization_id:
            raise NotFoundError("Uploaded resume does not match this job posting.")

        application = self._create_candidate_and_application(
            job=job,
            resume=resume,
            payload=payload,
            source=ApplicationSource.CANDIDATE_PORTAL,
            created_by_user_id=None,
        )
        ref_code = f"APP-{str(application.id).split('-')[0].upper()}"
        return PublicApplicationConfirmationResponse(
            application_id=application.id,
            reference_code=ref_code,
            job_id=job.id,
            job_title=job.title,
            status=application.status,
            submitted_at=application.submitted_at,
            message="Your application has been submitted successfully.",
        )

    def create_manual_application(
        self,
        current_user: User,
        payload: ManualApplicationCreateRequest,
    ) -> Application:
        if not payload.confirmed:
            raise AppError(
                message="Please confirm the candidate details before saving.",
                status_code=422,
                code="confirmation_required",
            )

        job = self.jobs.get_by_id_for_org(payload.job_id, current_user.organization_id)
        if job is None:
            raise NotFoundError("Job not found")
        if job.status == JobStatus.ARCHIVED:
            raise ConflictError("Cannot add applications to an archived job.")

        resume: Resume | None = None
        if payload.resume_id is not None:
            resume = self.resumes.get_by_id_for_org(payload.resume_id, current_user.organization_id)
            if resume is None:
                raise NotFoundError("Uploaded resume not found")

        return self._create_candidate_and_application(
            job=job,
            resume=resume,
            payload=payload,
            source=ApplicationSource.RECRUITER_UPLOAD,
            created_by_user_id=current_user.id,
        )

    def bulk_upload_resumes_for_job(
        self,
        *,
        current_user: User,
        job_id: uuid.UUID,
        files: list[tuple[str | None, str | None, bytes]],
    ) -> BulkResumeUploadResponse:
        if self.storage is None:
            raise AppError("Resume storage is unavailable", status_code=500, code="storage_error")

        job = self.jobs.get_by_id_for_org(job_id, current_user.organization_id)
        if job is None:
            raise NotFoundError("Job not found")
        if job.status == JobStatus.ARCHIVED:
            raise ConflictError("Cannot upload resumes to an archived job.")
        if not files:
            raise AppError("Please select at least one resume file to upload.", status_code=400)

        resume_service = ResumeService(self.db, self.storage)
        results: list[BulkResumeUploadResultItem] = []
        created_count = 0
        needs_review_count = 0
        duplicate_count = 0
        failed_count = 0

        for filename, content_type, data in files:
            display_name = filename or "resume"
            try:
                resume, extracted = resume_service.parse_recruiter_upload(
                    current_user=current_user,
                    filename=filename,
                    content_type=content_type,
                    data=data,
                    job_id=job.id,
                )
            except AppError as exc:
                failed_count += 1
                results.append(
                    BulkResumeUploadResultItem(
                        filename=display_name,
                        status="failed",
                        error=exc.message,
                    )
                )
                continue

            if not extracted.full_name or not extracted.email:
                needs_review_count += 1
                results.append(
                    BulkResumeUploadResultItem(
                        filename=resume.original_filename,
                        status="needs_review",
                        resume_id=resume.id,
                        extracted_data=extracted,
                        error="Missing full name or email; recruiter review required before saving.",
                    )
                )
                continue

            submission = ReviewedCandidateSubmissionBase(
                full_name=extracted.full_name,
                email=extracted.email,
                phone=extracted.phone,
                total_experience_years=extracted.total_experience_years,
                skills=extracted.skills,
                education=extracted.education,
                work_experience=extracted.work_experience,
                projects=extracted.projects,
            )
            try:
                application = self._create_candidate_and_application(
                    job=job,
                    resume=resume,
                    payload=submission,
                    source=ApplicationSource.RECRUITER_UPLOAD,
                    created_by_user_id=current_user.id,
                )
                created_count += 1
                results.append(
                    BulkResumeUploadResultItem(
                        filename=resume.original_filename,
                        status="application_created",
                        resume_id=resume.id,
                        application_id=application.id,
                        extracted_data=extracted,
                    )
                )
            except ConflictError as exc:
                duplicate_count += 1
                results.append(
                    BulkResumeUploadResultItem(
                        filename=resume.original_filename,
                        status="duplicate",
                        resume_id=resume.id,
                        extracted_data=extracted,
                        error=exc.message,
                    )
                )

        return BulkResumeUploadResponse(
            job_id=job.id,
            total_files=len(files),
            created_count=created_count,
            needs_review_count=needs_review_count,
            duplicate_count=duplicate_count,
            failed_count=failed_count,
            results=results,
        )

    def list_applications(
        self,
        current_user: User,
        *,
        job_id: uuid.UUID | None = None,
        source: str | None = None,
        status: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ApplicationResponse], int]:
        items, total = self.applications.list_for_org(
            organization_id=current_user.organization_id,
            job_id=job_id,
            source=source,
            status=status,
            search=search,
            page=page,
            page_size=page_size,
        )
        return [
            to_application_response(
                app,
                latest_evaluation=self.evaluations.get_latest_for_application(app.id),
            )
            for app in items
        ], total

    def get_application(self, current_user: User, application_id: uuid.UUID) -> ApplicationResponse:
        application = self.applications.get_by_id_for_org(
            application_id,
            current_user.organization_id,
        )
        if application is None:
            raise NotFoundError("Application not found")
        latest = self.evaluations.get_latest_for_application(application.id)
        return to_application_response(application, latest_evaluation=latest, include_timeline=True)

    def update_application_status(
        self,
        current_user: User,
        application_id: uuid.UUID,
        payload: ApplicationStatusUpdateRequest,
    ) -> ApplicationResponse:
        application = self.applications.get_by_id_for_org(
            application_id,
            current_user.organization_id,
        )
        if application is None:
            raise NotFoundError("Application not found")

        previous_status = application.status
        if previous_status != payload.status:
            application.status = payload.status
            self.db.add(application)
            self.db.add(
                CandidateActivity(
                    organization_id=current_user.organization_id,
                    application_id=application.id,
                    actor_user_id=current_user.id,
                    action="status_changed",
                    details=f"Status changed from '{previous_status}' to '{payload.status.value}'.",
                )
            )
            AuditService(self.db).record(
                organization_id=current_user.organization_id,
                actor_user_id=current_user.id,
                action="application_status_changed",
                resource_type="application",
                resource_id=application.id,
                summary=f"Changed application status from '{previous_status}' to '{payload.status.value}'.",
            )
            self.db.commit()

        reloaded = self.applications.get_by_id_for_org(application_id, current_user.organization_id)
        latest = self.evaluations.get_latest_for_application(application.id)
        return to_application_response(
            reloaded or application,
            latest_evaluation=latest,
            include_timeline=True,
        )

    def add_note(
        self,
        current_user: User,
        application_id: uuid.UUID,
        payload: RecruiterNoteCreateRequest,
    ) -> ApplicationResponse:
        application = self.applications.get_by_id_for_org(
            application_id,
            current_user.organization_id,
        )
        if application is None:
            raise NotFoundError("Application not found")

        self.db.add(
            RecruiterNote(
                organization_id=current_user.organization_id,
                application_id=application.id,
                author_user_id=current_user.id,
                content=payload.content,
            )
        )
        self.db.add(
            CandidateActivity(
                organization_id=current_user.organization_id,
                application_id=application.id,
                actor_user_id=current_user.id,
                action="note_added",
                details="Added a recruiter note.",
            )
        )
        self.db.commit()
        reloaded = self.applications.get_by_id_for_org(application_id, current_user.organization_id)
        latest = self.evaluations.get_latest_for_application(application.id)
        return to_application_response(
            reloaded or application,
            latest_evaluation=latest,
            include_timeline=True,
        )

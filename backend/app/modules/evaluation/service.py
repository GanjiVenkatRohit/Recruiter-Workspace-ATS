import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.modules.applications.models import Application, CandidateActivity
from app.modules.audit.service import AuditService
from app.modules.evaluation.engine import evaluate_candidate_against_rules
from app.modules.evaluation.models import (
    EvaluationCategory,
    EvaluationDetail,
    EvaluationResult,
    EvaluationRuleVersion,
)
from app.modules.evaluation.repository import EvaluationRepository
from app.modules.evaluation.schemas import (
    BulkEvaluationRunResponse,
    EvaluationDetailResponse,
    EvaluationOverrideRequest,
    EvaluationResultResponse,
    EvaluationRuleVersionResponse,
    EvaluationRulesUpsertRequest,
)
from app.modules.jobs.repository import JobRepository
from app.modules.users.models import User
from app.shared.exceptions import ConflictError, NotFoundError


def to_evaluation_result_response(
    result: EvaluationResult,
    application: Application | None = None,
) -> EvaluationResultResponse:
    """Serialize an evaluation result including criterion breakdown and effective category."""
    effective = (
        EvaluationCategory(result.override_category)
        if result.is_overridden and result.override_category
        else EvaluationCategory(result.category)
    )
    candidate = application.candidate if application else None
    return EvaluationResultResponse(
        id=result.id,
        application_id=result.application_id,
        candidate_id=candidate.id if candidate else None,
        candidate_name=candidate.full_name if candidate else None,
        candidate_email=candidate.email if candidate else None,
        rule_version_id=result.rule_version_id,
        rule_version_number=result.rule_version.version_number if result.rule_version else None,
        overall_score=result.overall_score,
        preferred_skills_score=result.preferred_skills_score,
        category=EvaluationCategory(result.category),
        effective_category=effective,
        summary_reason=result.summary_reason,
        is_overridden=result.is_overridden,
        override_category=(
            EvaluationCategory(result.override_category) if result.override_category else None
        ),
        override_reason=result.override_reason,
        overridden_at=result.overridden_at,
        evaluated_at=result.evaluated_at,
        details=[EvaluationDetailResponse.model_validate(d) for d in result.details],
    )


class EvaluationService:
    """Workflows for job evaluation rules, deterministic scoring, and recruiter overrides."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = EvaluationRepository(db)
        self.jobs = JobRepository(db)

    def get_active_rules(
        self,
        current_user: User,
        job_id: uuid.UUID,
    ) -> EvaluationRuleVersionResponse:
        job = self.jobs.get_by_id_for_org(job_id, current_user.organization_id)
        if job is None:
            raise NotFoundError("Job not found")

        active = self.repo.get_active_rule_for_job(job.id, current_user.organization_id)
        if active is None:
            return EvaluationRuleVersionResponse(job_id=job.id, version_number=0)
        return EvaluationRuleVersionResponse.model_validate(active)

    def save_rules(
        self,
        current_user: User,
        job_id: uuid.UUID,
        payload: EvaluationRulesUpsertRequest,
    ) -> EvaluationRuleVersionResponse:
        job = self.jobs.get_by_id_for_org(job_id, current_user.organization_id)
        if job is None:
            raise NotFoundError("Job not found")

        rule = self.repo.create_new_rule_version(
            organization_id=current_user.organization_id,
            job_id=job.id,
            user_id=current_user.id,
            min_experience_years=payload.min_experience_years,
            mandatory_skills=payload.mandatory_skills,
            preferred_skills=[item.model_dump() for item in payload.preferred_skills],
            required_education_keywords=payload.required_education_keywords,
            preferred_locations=payload.preferred_locations,
            shortlist_score_threshold=payload.shortlist_score_threshold,
        )
        AuditService(self.db).record(
            organization_id=current_user.organization_id,
            actor_user_id=current_user.id,
            action="evaluation_rules_updated",
            resource_type="job",
            resource_id=job.id,
            summary=f"Saved evaluation rule v{rule.version_number} for '{job.title}'.",
        )
        self.db.commit()
        self.db.refresh(rule)
        return EvaluationRuleVersionResponse.model_validate(rule)

    def list_rule_versions(
        self,
        current_user: User,
        job_id: uuid.UUID,
    ) -> list[EvaluationRuleVersionResponse]:
        job = self.jobs.get_by_id_for_org(job_id, current_user.organization_id)
        if job is None:
            raise NotFoundError("Job not found")
        versions = self.repo.list_rule_versions_for_job(job.id, current_user.organization_id)
        return [EvaluationRuleVersionResponse.model_validate(v) for v in versions]

    def _evaluate_application_with_rule(
        self,
        application: Application,
        rule: EvaluationRuleVersion,
        actor_user_id: uuid.UUID,
    ) -> EvaluationResult:
        candidate = application.candidate
        confirmed = application.confirmed_data or {}

        skills = candidate.skills if candidate and candidate.skills else confirmed.get("skills", [])
        exp_years = (
            candidate.total_experience_years
            if candidate and candidate.total_experience_years is not None
            else confirmed.get("total_experience_years")
        )
        education = (
            candidate.education
            if candidate and candidate.education
            else confirmed.get("education", [])
        )
        location = candidate.location if candidate else confirmed.get("location")

        outcome = evaluate_candidate_against_rules(
            candidate_skills=skills,
            candidate_experience_years=exp_years,
            candidate_education=education,
            candidate_location=location,
            min_experience_years=rule.min_experience_years,
            mandatory_skills=rule.mandatory_skills or [],
            preferred_skills=rule.preferred_skills or [],
            required_education_keywords=rule.required_education_keywords or [],
            preferred_locations=rule.preferred_locations or [],
            shortlist_score_threshold=rule.shortlist_score_threshold,
        )

        result = EvaluationResult(
            organization_id=application.organization_id,
            application_id=application.id,
            rule_version_id=rule.id,
            overall_score=outcome.overall_score,
            preferred_skills_score=outcome.preferred_skills_score,
            category=outcome.category,
            summary_reason=outcome.summary_reason,
        )
        details = [
            EvaluationDetail(
                criterion_key=d.criterion_key,
                criterion_label=d.criterion_label,
                is_mandatory=d.is_mandatory,
                status=d.status,
                score=d.score,
                max_score=d.max_score,
                explanation=d.explanation,
            )
            for d in outcome.details
        ]
        self.repo.save_evaluation(result, details)
        self.db.add(
            CandidateActivity(
                organization_id=application.organization_id,
                application_id=application.id,
                actor_user_id=actor_user_id,
                action="evaluation_run",
                details=(
                    f"Evaluated against rule v{rule.version_number}: "
                    f"{outcome.category.value} ({outcome.overall_score}%)."
                ),
            )
        )
        return result

    def evaluate_single_application(
        self,
        current_user: User,
        application_id: uuid.UUID,
    ) -> EvaluationResultResponse:
        app = self.db.scalar(
            select(Application)
            .options(joinedload(Application.candidate))
            .where(
                Application.id == application_id,
                Application.organization_id == current_user.organization_id,
            )
        )
        if app is None:
            raise NotFoundError("Application not found")

        rule = self.repo.get_active_rule_for_job(app.job_id, current_user.organization_id)
        if rule is None:
            raise ConflictError(
                "Please configure evaluation rules for this job before running evaluations."
            )

        result = self._evaluate_application_with_rule(app, rule, current_user.id)
        self.db.commit()
        loaded = self.repo.get_latest_for_application(app.id)
        return to_evaluation_result_response(loaded or result, app)

    def run_evaluations_for_job(
        self,
        current_user: User,
        job_id: uuid.UUID,
    ) -> BulkEvaluationRunResponse:
        job = self.jobs.get_by_id_for_org(job_id, current_user.organization_id)
        if job is None:
            raise NotFoundError("Job not found")

        rule = self.repo.get_active_rule_for_job(job.id, current_user.organization_id)
        if rule is None:
            raise ConflictError(
                "Please configure evaluation rules for this job before running evaluations."
            )

        apps = list(
            self.db.scalars(
                select(Application)
                .options(joinedload(Application.candidate))
                .where(
                    Application.job_id == job.id,
                    Application.organization_id == current_user.organization_id,
                )
            ).all()
        )

        for app in apps:
            self._evaluate_application_with_rule(app, rule, current_user.id)
        AuditService(self.db).record(
            organization_id=current_user.organization_id,
            actor_user_id=current_user.id,
            action="job_evaluations_run",
            resource_type="job",
            resource_id=job.id,
            summary=f"Evaluated {len(apps)} application(s) for '{job.title}' using rule v{rule.version_number}.",
        )
        self.db.commit()

        pairs = self.repo.list_latest_for_job(job.id, current_user.organization_id)
        serialized = [to_evaluation_result_response(res, app) for app, res in pairs]
        return BulkEvaluationRunResponse(
            job_id=job.id,
            rule_version_id=rule.id,
            rule_version_number=rule.version_number,
            evaluated_count=len(apps),
            shortlisted_count=sum(
                1 for r in serialized if r.effective_category == EvaluationCategory.SHORTLISTED
            ),
            needs_review_count=sum(
                1 for r in serialized if r.effective_category == EvaluationCategory.NEEDS_REVIEW
            ),
            not_matched_count=sum(
                1 for r in serialized if r.effective_category == EvaluationCategory.NOT_MATCHED
            ),
            results=serialized,
        )

    def list_job_evaluations(
        self,
        current_user: User,
        job_id: uuid.UUID,
    ) -> list[EvaluationResultResponse]:
        job = self.jobs.get_by_id_for_org(job_id, current_user.organization_id)
        if job is None:
            raise NotFoundError("Job not found")
        pairs = self.repo.list_latest_for_job(job.id, current_user.organization_id)
        return [to_evaluation_result_response(res, app) for app, res in pairs]

    def override_evaluation(
        self,
        current_user: User,
        application_id: uuid.UUID,
        payload: EvaluationOverrideRequest,
    ) -> EvaluationResultResponse:
        app = self.db.scalar(
            select(Application)
            .options(joinedload(Application.candidate))
            .where(
                Application.id == application_id,
                Application.organization_id == current_user.organization_id,
            )
        )
        if app is None:
            raise NotFoundError("Application not found")

        latest = self.repo.get_latest_for_application(app.id)
        if latest is None:
            raise ConflictError("No evaluation result exists for this application yet.")

        latest.is_overridden = True
        latest.override_category = payload.category
        latest.override_reason = payload.reason
        latest.overridden_by_user_id = current_user.id
        latest.overridden_at = datetime.now(timezone.utc)
        self.db.add(latest)
        self.db.add(
            CandidateActivity(
                organization_id=app.organization_id,
                application_id=app.id,
                actor_user_id=current_user.id,
                action="evaluation_overridden",
                details=f"Evaluation overridden to '{payload.category.value}': {payload.reason}",
            )
        )
        AuditService(self.db).record(
            organization_id=app.organization_id,
            actor_user_id=current_user.id,
            action="evaluation_overridden",
            resource_type="application",
            resource_id=app.id,
            summary=f"Overrode evaluation to '{payload.category.value}'.",
        )
        self.db.commit()
        reloaded = self.repo.get_latest_for_application(app.id)
        return to_evaluation_result_response(reloaded or latest, app)

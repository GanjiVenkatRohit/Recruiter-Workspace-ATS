import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from app.modules.applications.models import Application
from app.modules.evaluation.models import (
    EvaluationCategory,
    EvaluationDetail,
    EvaluationResult,
    EvaluationRuleVersion,
)


class EvaluationRepository:
    """Data-access operations for rule versions and evaluation results."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_active_rule_for_job(
        self,
        job_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> EvaluationRuleVersion | None:
        stmt = (
            select(EvaluationRuleVersion)
            .where(
                EvaluationRuleVersion.job_id == job_id,
                EvaluationRuleVersion.organization_id == organization_id,
                EvaluationRuleVersion.is_active.is_(True),
            )
            .order_by(EvaluationRuleVersion.version_number.desc())
        )
        return self.db.scalar(stmt)

    def list_rule_versions_for_job(
        self,
        job_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> list[EvaluationRuleVersion]:
        stmt = (
            select(EvaluationRuleVersion)
            .where(
                EvaluationRuleVersion.job_id == job_id,
                EvaluationRuleVersion.organization_id == organization_id,
            )
            .order_by(EvaluationRuleVersion.version_number.desc())
        )
        return list(self.db.scalars(stmt).all())

    def create_new_rule_version(
        self,
        *,
        organization_id: uuid.UUID,
        job_id: uuid.UUID,
        user_id: uuid.UUID,
        min_experience_years: float | None,
        mandatory_skills: list[str],
        preferred_skills: list[dict],
        required_education_keywords: list[str],
        preferred_locations: list[str],
        shortlist_score_threshold: float,
    ) -> EvaluationRuleVersion:
        max_ver_stmt = select(func.coalesce(func.max(EvaluationRuleVersion.version_number), 0)).where(
            EvaluationRuleVersion.job_id == job_id
        )
        next_version = int(self.db.scalar(max_ver_stmt) or 0) + 1

        self.db.execute(
            update(EvaluationRuleVersion)
            .where(EvaluationRuleVersion.job_id == job_id, EvaluationRuleVersion.is_active.is_(True))
            .values(is_active=False)
        )

        rule = EvaluationRuleVersion(
            organization_id=organization_id,
            job_id=job_id,
            version_number=next_version,
            created_by_user_id=user_id,
            min_experience_years=min_experience_years,
            mandatory_skills=mandatory_skills,
            preferred_skills=preferred_skills,
            required_education_keywords=required_education_keywords,
            preferred_locations=preferred_locations,
            shortlist_score_threshold=shortlist_score_threshold,
            is_active=True,
        )
        self.db.add(rule)
        self.db.flush()
        return rule

    def save_evaluation(
        self,
        result: EvaluationResult,
        details: list[EvaluationDetail],
    ) -> EvaluationResult:
        self.db.add(result)
        self.db.flush()
        for detail in details:
            detail.evaluation_result_id = result.id
            self.db.add(detail)
        self.db.flush()
        return result

    def get_latest_for_application(self, application_id: uuid.UUID) -> EvaluationResult | None:
        stmt = (
            select(EvaluationResult)
            .options(
                joinedload(EvaluationResult.details),
                joinedload(EvaluationResult.rule_version),
            )
            .where(EvaluationResult.application_id == application_id)
            .order_by(EvaluationResult.evaluated_at.desc())
        )
        return self.db.scalar(stmt)

    def list_latest_for_job(
        self,
        job_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> list[tuple[Application, EvaluationResult]]:
        apps_stmt = (
            select(Application)
            .options(joinedload(Application.candidate))
            .where(
                Application.job_id == job_id,
                Application.organization_id == organization_id,
            )
        )
        applications = list(self.db.scalars(apps_stmt).all())
        output: list[tuple[Application, EvaluationResult]] = []
        for app in applications:
            latest = self.get_latest_for_application(app.id)
            if latest is not None:
                output.append((app, latest))
        output.sort(key=lambda pair: pair[1].overall_score, reverse=True)
        return output

    def count_effective_categories_for_org(self, organization_id: uuid.UUID) -> tuple[int, int, int]:
        """Return (shortlisted, needs_review, not_matched) counts using latest evaluation per app."""
        app_ids = list(
            self.db.scalars(
                select(Application.id).where(Application.organization_id == organization_id)
            ).all()
        )
        shortlisted = 0
        needs_review = 0
        not_matched = 0
        for app_id in app_ids:
            latest = self.db.scalar(
                select(EvaluationResult)
                .where(EvaluationResult.application_id == app_id)
                .order_by(EvaluationResult.evaluated_at.desc())
            )
            if latest is None:
                continue
            effective = latest.override_category if latest.is_overridden and latest.override_category else latest.category
            if effective == EvaluationCategory.SHORTLISTED:
                shortlisted += 1
            elif effective == EvaluationCategory.NEEDS_REVIEW:
                needs_review += 1
            elif effective == EvaluationCategory.NOT_MATCHED:
                not_matched += 1
        return shortlisted, needs_review, not_matched

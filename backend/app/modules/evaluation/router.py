import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import require_recruiter
from app.modules.evaluation.schemas import (
    BulkEvaluationRunResponse,
    EvaluationOverrideRequest,
    EvaluationResultResponse,
    EvaluationRuleVersionResponse,
    EvaluationRulesUpsertRequest,
)
from app.modules.evaluation.service import EvaluationService
from app.modules.users.models import User

router = APIRouter(tags=["Evaluation (Recruiter)"])


@router.get("/jobs/{job_id}/rules", response_model=EvaluationRuleVersionResponse)
def get_job_rules(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> EvaluationRuleVersionResponse:
    """Get the active evaluation rule version for a job."""
    return EvaluationService(db).get_active_rules(current_user, job_id)


@router.put("/jobs/{job_id}/rules", response_model=EvaluationRuleVersionResponse)
def save_job_rules(
    job_id: uuid.UUID,
    payload: EvaluationRulesUpsertRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> EvaluationRuleVersionResponse:
    """Save a new active evaluation rule version for a job."""
    return EvaluationService(db).save_rules(current_user, job_id, payload)


@router.get("/jobs/{job_id}/rules/versions", response_model=list[EvaluationRuleVersionResponse])
def list_job_rule_versions(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> list[EvaluationRuleVersionResponse]:
    """List historical rule versions for a job."""
    return EvaluationService(db).list_rule_versions(current_user, job_id)


@router.post("/jobs/{job_id}/evaluations/run", response_model=BulkEvaluationRunResponse)
def run_job_evaluations(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> BulkEvaluationRunResponse:
    """Evaluate all applications for a job against its active rule version."""
    return EvaluationService(db).run_evaluations_for_job(current_user, job_id)


@router.get("/jobs/{job_id}/evaluations", response_model=list[EvaluationResultResponse])
def list_job_evaluations(
    job_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> list[EvaluationResultResponse]:
    """List latest evaluation results for a job sorted by score."""
    return EvaluationService(db).list_job_evaluations(current_user, job_id)


@router.post("/applications/{application_id}/evaluate", response_model=EvaluationResultResponse)
def evaluate_application(
    application_id: uuid.UUID,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> EvaluationResultResponse:
    """Run deterministic rule-based evaluation for a single application."""
    return EvaluationService(db).evaluate_single_application(current_user, application_id)


@router.post(
    "/applications/{application_id}/evaluations/override",
    response_model=EvaluationResultResponse,
)
def override_application_evaluation(
    application_id: uuid.UUID,
    payload: EvaluationOverrideRequest,
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> EvaluationResultResponse:
    """Record a recruiter override on an application's latest evaluation result."""
    return EvaluationService(db).override_evaluation(current_user, application_id, payload)

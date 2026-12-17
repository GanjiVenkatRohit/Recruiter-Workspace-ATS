from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.audit.schemas import AuditLogListResponse
from app.modules.audit.service import AuditService
from app.modules.auth.dependencies import require_recruiter
from app.modules.users.models import User

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    action: str | None = Query(default=None, max_length=64),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_recruiter),
    db: Session = Depends(get_db),
) -> AuditLogListResponse:
    """List organization-scoped audit log entries."""
    items, total = AuditService(db).list_for_org(
        organization_id=current_user.organization_id,
        action=action,
        page=page,
        page_size=page_size,
    )
    return AuditLogListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )

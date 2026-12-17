import uuid

from sqlalchemy.orm import Session

from app.modules.audit.models import AuditLog
from app.modules.audit.repository import AuditLogRepository
from app.modules.audit.schemas import AuditLogResponse


def to_audit_response(entry: AuditLog) -> AuditLogResponse:
    return AuditLogResponse(
        id=entry.id,
        action=entry.action,
        resource_type=entry.resource_type,
        resource_id=entry.resource_id,
        summary=entry.summary,
        actor_name=entry.actor.full_name if entry.actor else "System",
        created_at=entry.created_at,
    )


class AuditService:
    """Centralized audit logging helper (never records secrets, tokens, or resume content)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AuditLogRepository(db)

    def record(
        self,
        *,
        organization_id: uuid.UUID,
        actor_user_id: uuid.UUID | None,
        action: str,
        resource_type: str,
        resource_id: uuid.UUID | str | None,
        summary: str,
    ) -> AuditLog:
        entry = AuditLog(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            summary=summary,
        )
        return self.repo.create(entry)

    def list_for_org(
        self,
        *,
        organization_id: uuid.UUID,
        action: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AuditLogResponse], int]:
        items, total = self.repo.list_for_org(
            organization_id=organization_id,
            action=action,
            page=page,
            page_size=page_size,
        )
        return [to_audit_response(item) for item in items], total

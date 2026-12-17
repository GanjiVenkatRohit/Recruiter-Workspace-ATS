import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.modules.audit.models import AuditLog


class AuditLogRepository:
    """Data-access operations for audit logs."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, entry: AuditLog) -> AuditLog:
        self.db.add(entry)
        self.db.flush()
        return entry

    def list_for_org(
        self,
        *,
        organization_id: uuid.UUID,
        action: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        conditions = [AuditLog.organization_id == organization_id]
        if action and action.strip():
            conditions.append(AuditLog.action == action.strip())

        total = int(self.db.scalar(select(func.count()).select_from(AuditLog).where(*conditions)) or 0)
        stmt = (
            select(AuditLog)
            .options(joinedload(AuditLog.actor))
            .where(*conditions)
            .order_by(AuditLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

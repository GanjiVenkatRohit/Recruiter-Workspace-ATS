import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.auth.models import RefreshSession


class RefreshSessionRepository:
    """Data-access operations for refresh sessions."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, user_id: uuid.UUID, token_hash: str, expires_at: datetime) -> RefreshSession:
        session = RefreshSession(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.db.add(session)
        self.db.flush()
        return session

    def get_by_token_hash(self, token_hash: str) -> RefreshSession | None:
        stmt = select(RefreshSession).where(RefreshSession.token_hash == token_hash)
        return self.db.scalar(stmt)

    def revoke(self, session: RefreshSession) -> None:
        session.revoked_at = datetime.now(timezone.utc)
        self.db.add(session)
        self.db.flush()

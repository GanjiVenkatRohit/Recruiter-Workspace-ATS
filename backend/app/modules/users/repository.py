import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.modules.users.models import User


class UserRepository:
    """Data-access operations for recruiter users."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        stmt = select(User).options(joinedload(User.organization)).where(User.id == user_id)
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        stmt = select(User).options(joinedload(User.organization)).where(User.email == normalized)
        return self.db.scalar(stmt)

    def create(
        self,
        *,
        organization_id: uuid.UUID,
        full_name: str,
        email: str,
        password_hash: str,
        role: str,
    ) -> User:
        user = User(
            organization_id=organization_id,
            full_name=full_name.strip(),
            email=email.strip().lower(),
            password_hash=password_hash,
            role=role,
            is_active=True,
        )
        self.db.add(user)
        self.db.flush()
        return user

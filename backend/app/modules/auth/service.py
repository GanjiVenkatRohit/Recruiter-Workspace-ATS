from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.modules.audit.service import AuditService
from app.modules.auth.repository import RefreshSessionRepository
from app.modules.auth.schemas import LoginRequest, RegisterRequest
from app.modules.organizations.repository import OrganizationRepository
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.shared.exceptions import ConflictError, UnauthorizedError
from app.shared.permissions import UserRole


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


class AuthService:
    """Authentication workflows: registration, login, token rotation, and logout."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.orgs = OrganizationRepository(db)
        self.sessions = RefreshSessionRepository(db)
        self.settings = get_settings()

    def _issue_session_tokens(self, user: User) -> tuple[str, str]:
        access_token = create_access_token(
            subject=str(user.id),
            extra_claims={
                "org_id": str(user.organization_id),
                "role": user.role,
            },
        )
        raw_refresh = generate_refresh_token()
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=self.settings.refresh_token_expire_days
        )
        self.sessions.create(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=expires_at,
        )
        return access_token, raw_refresh

    def register(self, payload: RegisterRequest) -> tuple[User, str, str]:
        if self.users.get_by_email(payload.email) is not None:
            raise ConflictError("An account with this email already exists")

        org_name = payload.organization_name or f"{payload.full_name}'s Workspace"
        try:
            org = self.orgs.create(name=org_name)
            user = self.users.create(
                organization_id=org.id,
                full_name=payload.full_name,
                email=payload.email,
                password_hash=hash_password(payload.password),
                role=UserRole.RECRUITER,
            )
            access_token, raw_refresh = self._issue_session_tokens(user)
            AuditService(self.db).record(
                organization_id=org.id,
                actor_user_id=user.id,
                action="recruiter_registered",
                resource_type="user",
                resource_id=user.id,
                summary=f"Recruiter '{user.full_name}' registered workspace '{org.name}'.",
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError("An account with this email already exists") from exc

        loaded_user = self.users.get_by_id(user.id)
        return loaded_user or user, access_token, raw_refresh

    def login(self, payload: LoginRequest) -> tuple[User, str, str]:
        user = self.users.get_by_email(payload.email)
        if (
            user is None
            or not user.is_active
            or not verify_password(payload.password, user.password_hash)
        ):
            raise UnauthorizedError("Invalid email or password")

        access_token, raw_refresh = self._issue_session_tokens(user)
        AuditService(self.db).record(
            organization_id=user.organization_id,
            actor_user_id=user.id,
            action="recruiter_logged_in",
            resource_type="user",
            resource_id=user.id,
            summary=f"Recruiter '{user.full_name}' signed in.",
        )
        self.db.commit()
        return user, access_token, raw_refresh

    def refresh(self, raw_refresh_token: str | None) -> tuple[User, str, str]:
        if not raw_refresh_token:
            raise UnauthorizedError("Refresh token is missing")

        session = self.sessions.get_by_token_hash(hash_token(raw_refresh_token))
        if session is None or session.revoked_at is not None:
            raise UnauthorizedError("Invalid or revoked refresh session")

        if _ensure_utc(session.expires_at) <= datetime.now(timezone.utc):
            self.sessions.revoke(session)
            self.db.commit()
            raise UnauthorizedError("Refresh session has expired")

        user = self.users.get_by_id(session.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("User account is inactive or unavailable")

        # Rotate refresh token on every use so stolen tokens cannot be replayed.
        self.sessions.revoke(session)
        access_token, new_refresh = self._issue_session_tokens(user)
        self.db.commit()
        return user, access_token, new_refresh

    def logout(self, raw_refresh_token: str | None) -> None:
        if not raw_refresh_token:
            return
        session = self.sessions.get_by_token_hash(hash_token(raw_refresh_token))
        if session is not None and session.revoked_at is None:
            self.sessions.revoke(session)
            user = self.users.get_by_id(session.user_id)
            if user is not None:
                AuditService(self.db).record(
                    organization_id=user.organization_id,
                    actor_user_id=user.id,
                    action="recruiter_logged_out",
                    resource_type="user",
                    resource_id=user.id,
                    summary=f"Recruiter '{user.full_name}' signed out.",
                )
            self.db.commit()

import time
import uuid
from collections import defaultdict, deque
from threading import Lock

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.shared.exceptions import AppError, ForbiddenError, UnauthorizedError
from app.shared.permissions import RECRUITER_ROLES


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by client IP and route bucket."""

    def __init__(self, max_requests: int = 20, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                raise AppError(
                    message="Too many requests. Please wait a moment and try again.",
                    status_code=429,
                    code="rate_limited",
                )
            bucket.append(now)


auth_rate_limiter = SlidingWindowRateLimiter(max_requests=25, window_seconds=60)


def rate_limit_auth(request: Request) -> None:
    """Rate limit sensitive authentication endpoints by client IP outside test mode."""
    settings = get_settings()
    if settings.app_env == "test":
        return
    client_host = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"auth:{client_host}:{request.url.path}")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Authenticate recruiter via HTTP-only access token cookie."""
    settings = get_settings()
    token = request.cookies.get(settings.access_cookie_name)
    if not token:
        raise UnauthorizedError("Authentication required")

    payload = decode_access_token(token)
    if payload is None:
        raise UnauthorizedError("Invalid or expired authentication token")

    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except ValueError as exc:
        raise UnauthorizedError("Invalid authentication token subject") from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Account not found or inactive")

    return user


def require_recruiter(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user holds a recruiter or admin role."""
    if current_user.role not in RECRUITER_ROLES:
        raise ForbiddenError("Recruiter access is required")
    return current_user

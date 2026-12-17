from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.modules.auth.dependencies import rate_limit_auth, require_recruiter
from app.modules.auth.schemas import AuthSessionResponse, LoginRequest, RegisterRequest
from app.modules.auth.service import AuthService
from app.modules.users.models import User
from app.modules.users.schemas import UserResponse
from app.shared.schemas import MessageResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.access_cookie_name,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/api/v1",
    )
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path="/api/v1/auth",
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.access_cookie_name,
        path="/api/v1",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path="/api/v1/auth",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )


@router.post(
    "/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth)],
)
def register_recruiter(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    """Register a new recruiter account and start an authenticated cookie session."""
    user, access_token, refresh_token = AuthService(db).register(payload)
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthSessionResponse(
        message="Recruiter account created successfully",
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/signup",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth)],
    include_in_schema=False,
)
def signup_alias(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    """Alias for /register matching architecture.md naming."""
    return register_recruiter(payload=payload, response=response, db=db)


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    dependencies=[Depends(rate_limit_auth)],
)
def login_recruiter(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    """Authenticate an existing recruiter and issue HTTP-only session cookies."""
    user, access_token, refresh_token = AuthService(db).login(payload)
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthSessionResponse(
        message="Logged in successfully",
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=AuthSessionResponse)
def refresh_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    """Rotate refresh cookie and issue a fresh short-lived access cookie."""
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    user, access_token, new_refresh = AuthService(db).refresh(raw_refresh)
    _set_auth_cookies(response, access_token, new_refresh)
    return AuthSessionResponse(
        message="Session refreshed",
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout_recruiter(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the refresh session and clear authentication cookies."""
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    AuthService(db).logout(raw_refresh)
    _clear_auth_cookies(response)
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(require_recruiter)) -> UserResponse:
    """Return the currently authenticated recruiter profile."""
    return UserResponse.model_validate(current_user)

from enum import StrEnum


class UserRole(StrEnum):
    """Supported workspace roles."""

    RECRUITER = "recruiter"
    ADMIN = "admin"


RECRUITER_ROLES: frozenset[str] = frozenset({UserRole.RECRUITER, UserRole.ADMIN})

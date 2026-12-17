from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and backend/.env."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Recruiter Workspace ATS"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = True

    database_url: str = (
        "postgresql+psycopg://postgres:YOUR_POSTGRES_PASSWORD@127.0.0.1:5432/ats_db"
    )

    secret_key: str = "dev-only-change-before-prod-8d4f2c9a1e6b3075f1a9c4e2b8d60317"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    access_cookie_name: str = "ats_access_token"
    refresh_cookie_name: str = "ats_refresh_token"

    candidate_portal_origin: str = "http://localhost:5173"
    recruiter_portal_origin: str = "http://localhost:5174"

    resume_storage_backend: Literal["local", "cloud"] = "local"
    resume_upload_dir: str = "./uploads/resumes"
    max_resume_size_mb: int = 5

    @property
    def cors_origins(self) -> list[str]:
        """Return unique non-empty allowed frontend origins."""
        origins = [self.candidate_portal_origin, self.recruiter_portal_origin]
        return list(dict.fromkeys(origin.strip() for origin in origins if origin.strip()))


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()

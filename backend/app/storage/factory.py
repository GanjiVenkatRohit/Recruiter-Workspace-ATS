from pathlib import Path

from app.core.config import BACKEND_ROOT, get_settings
from app.shared.exceptions import AppError
from app.storage.base import ResumeStorage
from app.storage.local_storage import LocalResumeStorage


def get_resume_storage() -> ResumeStorage:
    """Instantiate the configured resume storage provider."""
    settings = get_settings()
    if settings.resume_storage_backend == "local":
        configured_path = Path(settings.resume_upload_dir)
        upload_dir = (
            configured_path if configured_path.is_absolute() else (BACKEND_ROOT / configured_path)
        )
        return LocalResumeStorage(base_dir=upload_dir)

    raise AppError(
        message="Cloud resume storage is not configured in this environment",
        status_code=501,
        code="storage_not_configured",
    )

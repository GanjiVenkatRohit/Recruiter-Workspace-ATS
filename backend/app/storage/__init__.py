from app.storage.base import ResumeStorage
from app.storage.factory import get_resume_storage
from app.storage.local_storage import LocalResumeStorage

__all__ = ["LocalResumeStorage", "ResumeStorage", "get_resume_storage"]

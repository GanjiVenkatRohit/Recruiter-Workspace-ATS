import re
import uuid
from pathlib import Path

from app.shared.exceptions import AppError, NotFoundError

_SAFE_EXTENSION_RE = re.compile(r"^[a-z0-9]{1,10}$")
_SAFE_KEY_RE = re.compile(r"^[a-f0-9]{32}\.[a-z0-9]{1,10}$")


class LocalResumeStorage:
    """Local filesystem resume storage with path-traversal protection."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir.resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_key(self, storage_key: str) -> Path:
        if not _SAFE_KEY_RE.match(storage_key):
            raise AppError("Invalid storage key", status_code=400, code="invalid_storage_key")
        candidate = (self.base_dir / storage_key).resolve()
        try:
            candidate.relative_to(self.base_dir)
        except ValueError as exc:
            raise AppError("Invalid storage path", status_code=400, code="invalid_storage_path") from exc
        return candidate

    def save(self, data: bytes, extension: str) -> str:
        clean_ext = extension.lower().lstrip(".")
        if not _SAFE_EXTENSION_RE.match(clean_ext):
            raise AppError("Unsupported file extension", status_code=400, code="invalid_extension")

        storage_key = f"{uuid.uuid4().hex}.{clean_ext}"
        target = self._resolve_key(storage_key)
        target.write_bytes(data)
        return storage_key

    def get_bytes(self, storage_key: str) -> bytes:
        target = self._resolve_key(storage_key)
        if not target.is_file():
            raise NotFoundError("Stored resume file not found")
        return target.read_bytes()

    def delete(self, storage_key: str) -> None:
        target = self._resolve_key(storage_key)
        if target.is_file():
            target.unlink()

    def exists(self, storage_key: str) -> bool:
        target = self._resolve_key(storage_key)
        return target.is_file()

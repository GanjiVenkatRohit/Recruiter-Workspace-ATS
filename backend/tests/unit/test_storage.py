from pathlib import Path

import pytest

from app.shared.exceptions import AppError, NotFoundError
from app.storage.local_storage import LocalResumeStorage


def test_local_storage_save_get_and_delete(tmp_path: Path) -> None:
    storage = LocalResumeStorage(base_dir=tmp_path / "resumes")
    payload = b"%PDF-1.4 sample binary content"

    key = storage.save(payload, "pdf")
    assert key.endswith(".pdf")
    assert storage.exists(key) is True
    assert storage.get_bytes(key) == payload

    storage.delete(key)
    assert storage.exists(key) is False
    with pytest.raises(NotFoundError):
        storage.get_bytes(key)


def test_local_storage_rejects_path_traversal(tmp_path: Path) -> None:
    storage = LocalResumeStorage(base_dir=tmp_path / "resumes")

    for bad_key in ("../secret.pdf", "..\\secret.pdf", "/etc/passwd", "arbitrary.pdf"):
        with pytest.raises(AppError):
            storage.get_bytes(bad_key)

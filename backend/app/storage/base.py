from typing import Protocol


class ResumeStorage(Protocol):
    """Provider-agnostic storage interface for private resume files."""

    def save(self, data: bytes, extension: str) -> str:
        """Persist file bytes and return an opaque storage key."""
        ...

    def get_bytes(self, storage_key: str) -> bytes:
        """Retrieve file bytes for the given storage key."""
        ...

    def delete(self, storage_key: str) -> None:
        """Delete the stored file for the given storage key if it exists."""
        ...

    def exists(self, storage_key: str) -> bool:
        """Return whether the storage key exists."""
        ...

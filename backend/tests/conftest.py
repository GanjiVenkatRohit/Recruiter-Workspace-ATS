import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-for-unit-tests-only-1234567890"
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.applications.models import (  # noqa: E402, F401
    Application,
    CandidateActivity,
    RecruiterNote,
)
from app.modules.audit.models import AuditLog  # noqa: E402, F401
from app.modules.auth.models import RefreshSession  # noqa: E402, F401
from app.modules.candidates.models import Candidate  # noqa: E402, F401
from app.modules.evaluation.models import (  # noqa: E402, F401
    EvaluationDetail,
    EvaluationResult,
    EvaluationRuleVersion,
)
from app.modules.jobs.models import Job  # noqa: E402, F401
from app.modules.organizations.models import Organization  # noqa: E402, F401
from app.modules.resumes.models import Resume, ResumeExtraction  # noqa: E402, F401
from app.modules.resumes.router import get_storage  # noqa: E402
from app.modules.users.models import User  # noqa: E402, F401
from app.storage.local_storage import LocalResumeStorage  # noqa: E402

get_settings.cache_clear()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Provide a clean isolated SQLite database session per test."""
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=Session)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def test_storage(tmp_path: Path) -> LocalResumeStorage:
    """Provide an isolated temporary local resume storage directory per test."""
    return LocalResumeStorage(base_dir=tmp_path / "resumes")


@pytest.fixture()
def client(
    db_session: Session,
    test_storage: LocalResumeStorage,
) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to isolated DB and storage."""
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_storage] = lambda: test_storage
    with TestClient(app) as test_client:
        yield test_client

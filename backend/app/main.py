from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.modules.applications.router import public_router as public_applications_router
from app.modules.applications.router import recruiter_router as applications_router
from app.modules.audit.router import router as audit_router
from app.modules.auth.router import router as auth_router
from app.modules.candidates.router import router as candidates_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.evaluation.router import router as evaluation_router
from app.modules.jobs.router import public_router as public_jobs_router
from app.modules.jobs.router import recruiter_router as jobs_router
from app.modules.resumes.router import public_router as public_resumes_router
from app.modules.resumes.router import recruiter_router as resumes_router
from app.shared.exceptions import register_exception_handlers
from app.shared.schemas import HealthResponse


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(debug=settings.debug)

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.get("/health", response_model=HealthResponse, tags=["System"])
    def health_check() -> HealthResponse:
        return HealthResponse(status="ok", environment=settings.app_env)

    api_v1 = APIRouter(prefix="/api/v1")
    api_v1.include_router(auth_router)
    api_v1.include_router(dashboard_router)
    api_v1.include_router(jobs_router)
    api_v1.include_router(public_jobs_router)
    api_v1.include_router(resumes_router)
    api_v1.include_router(public_resumes_router)
    api_v1.include_router(applications_router)
    api_v1.include_router(public_applications_router)
    api_v1.include_router(candidates_router)
    api_v1.include_router(evaluation_router)
    api_v1.include_router(audit_router)
    app.include_router(api_v1)

    return app


app = create_app()

# Project Build Memory Log — Recruiter Workspace 2.0 (ATS)

> Running chronological log of architectural decisions, environment setup, implemented phases, files created/modified, and verification results so future sessions and contributors can pick up seamlessly.

---

## Key Architectural & Stack Decisions

- **Recorded:** `2026-12-16 14:23–14:50 IST (+05:30)`
- **Architecture:** Dual-portal monorepo (two separate React frontends, one shared FastAPI backend, one PostgreSQL database) per `architecture.md` and `PRD.md`.
- **Frontend Stack:** **React + JavaScript** (user preference; JSX/JS instead of TypeScript), Vite, Tailwind CSS, React Router, TanStack Query, Zustand (Recruiter Portal UI state), Lucide React icons.
- **Backend Organization:** Feature-based modules under `backend/app/modules/` (per `PRD.md`), keeping routers, schemas, models, services, and repositories cleanly separated.
- **Authentication Strategy:** Short-lived JWT access token + revocable opaque refresh token stored in **HTTP-only cookies** (`ats_access_token`, `ats_refresh_token`), Argon2 password hashing (`argon2-cffi`), and server-side `refresh_sessions` table with refresh rotation on `/api/v1/auth/refresh` and revocation on `/api/v1/auth/logout`.
- **Database:** Local **PostgreSQL 18.4** on `127.0.0.1:5432`, database `ats_db`.
- **Initial AI Boundary:** Deterministic parsing and rule-based evaluation only; no AI/LLM dependencies.

---

## Step-by-Step Build History

### 2026-12-16 14:15 IST — Requirements Analysis & Environment Inspection
- Reviewed `PRD.md` (v2.0) and `architecture.md` (v1.0).
- Verified local tooling: Python `3.12.7`, Node `v25.0.0`, `npm 11.6.2`, PostgreSQL `18.4` (`psql` at `C:\Program Files\PostgreSQL\18\bin\`). (`pnpm` and `docker` are not installed locally.)
- Resolved PostgreSQL local access (`ATS Server` on `127.0.0.1:5432`) and created the `ats_db` database.

---

### 2026-12-16 14:49–15:18 IST — Phase 1: Foundation & Recruiter Authentication (Completed)

#### 1. Root & Monorepo Configuration
- Created `.gitignore` (ignores `.env`, `.venv/`, `node_modules/`, `dist/`, and `backend/uploads/resumes/*` except `.gitkeep`).
- Created `.env.example` and `backend/.env` (local PostgreSQL `ats_db` connection string, JWT/cookie settings, CORS origins for `http://localhost:5173` and `http://localhost:5174`, storage settings).
- Created `README.md` with local setup, Alembic migration, backend, frontend, and test commands.
- Created `backend/uploads/resumes/.gitkeep` for Phase 3 private local resume storage.

#### 2. Backend Core, Shared Utilities & Auth Modules
- `backend/requirements.txt` & `backend/pyproject.toml` (configured Pytest `pythonpath = ["."]`).
- `backend/app/core/`:
  - `config.py` — `Settings` (`pydantic-settings`) loading `backend/.env`.
  - `database.py` — SQLAlchemy 2.0 `Engine`, `SessionLocal`, `Base`, `get_db`.
  - `security.py` — Argon2id `hash_password`/`verify_password`, JWT `create_access_token`/`decode_access_token`, `generate_refresh_token`, SHA-256 `hash_token`.
  - `logging.py` — `configure_logging`.
- `backend/app/shared/`:
  - `exceptions.py` — `AppError`, `UnauthorizedError`, `ForbiddenError`, `ConflictError`, `NotFoundError`, and FastAPI exception handler registration.
  - `permissions.py` — `UserRole` (`recruiter`, `admin`) and `RECRUITER_ROLES`.
  - `schemas.py` — `MessageResponse`, `HealthResponse`.
- `backend/app/modules/organizations/`:
  - `models.py` (`Organization`), `schemas.py` (`OrganizationResponse`), `repository.py` (`OrganizationRepository`).
- `backend/app/modules/users/`:
  - `models.py` (`User`), `schemas.py` (`UserResponse`), `repository.py` (`UserRepository`).
- `backend/app/modules/auth/`:
  - `models.py` (`RefreshSession`), `schemas.py` (`RegisterRequest`, `LoginRequest`, `AuthSessionResponse`), `repository.py` (`RefreshSessionRepository`).
  - `service.py` (`AuthService`: `register`, `login`, `refresh` with rotation, `logout` with revocation).
  - `dependencies.py` (`get_current_user`, `require_recruiter`, `SlidingWindowRateLimiter` on auth endpoints).
  - `router.py` (`POST /api/v1/auth/register`, `POST /api/v1/auth/signup` alias, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`).
- `backend/app/modules/dashboard/`:
  - `router.py` (`GET /api/v1/dashboard/summary` protected by `require_recruiter`).
- `backend/app/main.py` — FastAPI app factory with CORS (`allow_credentials=True`), `/health`, and `/api/v1` router.

#### 3. Database Migrations (Alembic)
- Created `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`.
- Created `backend/alembic/versions/0001_initial_auth_tables.py` (`organizations`, `users`, `refresh_sessions` tables & indexes).
- Executed `.\.venv\Scripts\python.exe -m alembic upgrade head` against local PostgreSQL `ats_db` — succeeded (`0001_initial_auth`).

#### 4. Frontend Portals (React + JavaScript)
- **Recruiter Portal (`frontend/recruiter-portal/`, port `5174`):**
  - `package.json`, `vite.config.js` (proxies `/api` and `/health` to `http://127.0.0.1:8000`), `tailwind.config.js`, `postcss.config.js`, `index.html`, `src/index.css`, `src/main.jsx`, `src/App.jsx`.
  - `src/services/apiClient.js` — `fetch` wrapper with `credentials: 'include'` and automatic single-flight `/auth/refresh` retry on `401`.
  - `src/services/authApi.js`, `src/services/dashboardApi.js`.
  - `src/stores/authStore.js` — Zustand UI user state (no tokens/passwords stored in browser storage).
  - `src/routes/ProtectedRoute.jsx` — Verifies session via `/api/v1/auth/me` before rendering protected routes.
  - `src/components/layout/DashboardLayout.jsx` — Sidebar shell (Dashboard active; Jobs, Manual Upload, Candidates, Applications marked for Phases 2–5) + Sign out button.
  - `src/pages/auth/LoginPage.jsx`, `src/pages/auth/SignupPage.jsx`, `src/pages/DashboardPage.jsx`.
- **Candidate Portal (`frontend/candidate-portal/`, port `5173`):**
  - `package.json`, `vite.config.js` (proxies `/api` and `/health` to `http://127.0.0.1:8000`), `tailwind.config.js`, `postcss.config.js`, `index.html`, `src/index.css`, `src/main.jsx`, `src/App.jsx`.
  - `src/pages/CareersPage.jsx` — Public careers shell ready for Phase 2 job listings.

#### 5. Phase 1 Verification Results
- **Backend Pytest (`backend/tests/`):** `11 passed` (`tests/unit/test_security.py` and `tests/api/test_auth.py`) using isolated in-memory SQLite.
- **Frontend Production Builds (`npm run build`):** Both `frontend/recruiter-portal` and `frontend/candidate-portal` built cleanly with Vite.
- **Live E2E Check (User Verified at `2026-12-16 15:18 IST`):**
  - Ran Alembic migration `0001_initial_auth` against PostgreSQL `ats_db`.
  - Started Uvicorn via `backend\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000`.
  - Registered a recruiter account via Recruiter Portal and confirmed authenticated Dashboard access works.

---

### 2026-12-16 15:25–15:30 IST — Phase 2: Job Management & Public Careers Portal (Completed)

#### 1. Backend `jobs` Module & Dashboard Integration
- `backend/app/modules/jobs/models.py` — Added `Job` ORM model (`draft`, `published`, `closed`, `archived` statuses; `full_time`, `part_time`, `contract`, `internship` employment types; experience range; `published_at` / `closed_at`; organization & creator foreign keys).
- `backend/app/modules/jobs/schemas.py` — Added `JobCreateRequest`, `JobUpdateRequest`, `JobResponse`, `JobListResponse`, `PublicJobResponse`, and `PublicJobListResponse`.
- `backend/app/modules/jobs/repository.py` — Added `JobRepository` with org-scoped listing/search/active-count queries and public `published`-only filtering.
- `backend/app/modules/jobs/service.py` — Added `JobService` enforcing organization isolation, status transitions (`publish`, `close`, `archive`), archived-job edit guards, and public visibility rules.
- `backend/app/modules/jobs/router.py` — Added:
  - Recruiter APIs (`/api/v1/jobs`): `POST`, `GET`, `GET /{job_id}`, `PATCH /{job_id}`, `POST /{job_id}/publish`, `POST /{job_id}/close`, `POST /{job_id}/archive`.
  - Public Careers APIs (`/api/v1/public/jobs`): `GET` (with `search`, `department`, `location`, `employment_type`, pagination) and `GET /{job_id}`.
- Updated `backend/app/modules/dashboard/router.py` so `active_jobs` queries live `published` jobs count per organization.
- Updated `backend/app/main.py` and `backend/alembic/env.py` to register `Job` and mount both job routers.
- Created `backend/alembic/versions/0002_jobs_table.py`.

#### 2. Frontend Updates (React + JavaScript)
- **Recruiter Portal (`frontend/recruiter-portal/`):**
  - Added `src/services/jobsApi.js` and `src/components/jobs/JobStatusBadge.jsx`.
  - Added `src/pages/jobs/JobsPage.jsx`, `src/pages/jobs/JobFormPage.jsx`, and `src/pages/jobs/JobDetailsPage.jsx`.
  - Enabled **Jobs** navigation in `src/components/layout/DashboardLayout.jsx` and wired `/jobs`, `/jobs/new`, `/jobs/:jobId`, and `/jobs/:jobId/edit` in `src/App.jsx`.
- **Candidate Portal (`frontend/candidate-portal/`):**
  - Added `src/services/apiClient.js` and `src/services/publicJobsApi.js`.
  - Updated `src/pages/CareersPage.jsx` with live published job listings, keyword search, and department/location/employment-type filters.
  - Added `src/pages/JobDetailsPage.jsx` and wired `/jobs/:jobId` in `src/App.jsx`.

#### 3. Phase 2 Verification Results
- **Backend Pytest (`backend/tests/`):** `15 passed` (`tests/api/test_auth.py`, `tests/api/test_jobs.py`, `tests/unit/test_security.py`) in isolated SQLite test DB.
- **Alembic Migration Check (`alembic upgrade head --sql`):** Verified `0002_jobs_table` PostgreSQL DDL generation cleanly. *(Pending local run: `alembic upgrade head` against live `ats_db`.)*
- **Frontend Production Builds (`npm run build`):** Both `frontend/recruiter-portal` (`3.90s`) and `frontend/candidate-portal` (`4.20s`) built cleanly.

---

### 2026-12-16 18:38–18:50 IST — Phase 3: Resume Storage Abstraction, Validation & Deterministic Extraction (Completed)

#### 1. Dependencies & Storage Abstraction
- Added `pymupdf>=1.24.0,<2.0.0` and `python-docx>=1.1.2,<2.0.0` to `backend/requirements.txt` and installed them into `backend/.venv`.
- `backend/app/storage/`:
  - `base.py` — `ResumeStorage` Protocol (`save`, `get_bytes`, `delete`, `exists`).
  - `local_storage.py` — `LocalResumeStorage` generating UUID keys, resolving inside `backend/uploads/resumes/`, and enforcing path-traversal protection.
  - `factory.py` — `get_resume_storage()` selecting the configured storage provider.

#### 2. Deterministic Resume Parsing & Field Extraction
- `backend/app/modules/extraction/`:
  - `pdf_parser.py` — PyMuPDF text extraction with corrupt/password-protected PDF handling.
  - `docx_parser.py` — `python-docx` paragraph + table text extraction.
  - `skills_dict.py` — Canonical skills dictionary & aliases with boundary-aware matching (`extract_skills`).
  - `field_extractor.py` — Deterministic extractors for full name, email, phone, section splitting, education, work experience, total experience years (merged intervals), and projects.
  - `normalizer.py` — `ExtractedResumeData` Pydantic schema and `extract_and_normalize_resume` (leaves missing fields empty and populates `uncertain_fields`).

#### 3. Resumes Module, Security & Migration
- `backend/app/modules/resumes/`:
  - `models.py` (`Resume`, `ResumeExtraction`), `schemas.py` (`ResumeMetadataResponse`, `ResumeParseResponse`), `validation.py` (`validate_resume_upload` checking extension, size, MIME, `%PDF-` / DOCX ZIP `word/document.xml` signatures), `repository.py`, `service.py`, `router.py`.
  - Endpoints mounted in `backend/app/main.py`:
    - `POST /api/v1/public/resumes/parse` (rate-limited public pre-fill parse)
    - `POST /api/v1/resumes/parse` (recruiter protected)
    - `GET /api/v1/resumes/{resume_id}` (recruiter protected, org-scoped, hides `storage_key`)
    - `GET /api/v1/resumes/{resume_id}/download` (recruiter protected, org-scoped attachment download)
- Created `backend/alembic/versions/0003_resumes_tables.py` and registered models in `backend/alembic/env.py`.

#### 4. Phase 3 Verification Results
- **Backend Pytest (`backend/tests/`):** `22 passed` (`test_auth.py`, `test_jobs.py`, `test_resumes.py`, `test_extraction.py`, `test_security.py`, `test_storage.py`).
- **Alembic Migration Check (`alembic upgrade head --sql`):** Verified `0003_resumes_tables` PostgreSQL DDL generation cleanly. *(Pending local run: `alembic upgrade head` against live `ats_db`.)*

---

### 2026-12-16 19:05–19:15 IST — Phase 4: Candidate Auto-Fill Application & Recruiter Manual Upload Flows (Completed)

#### 1. Backend `candidates` & `applications` Modules
- `backend/app/modules/candidates/`:
  - `models.py` (`Candidate` with unique `(organization_id, email)` constraint, skills/education/experience/projects JSON), `schemas.py`, `repository.py` (`CandidateRepository` with `upsert_for_org`).
- `backend/app/modules/applications/`:
  - `models.py` (`Application`, `ApplicationSource`: `candidate_portal` / `recruiter_upload`, `ApplicationStatus`, unique `(job_id, candidate_id)` constraint, `confirmed_data` snapshot).
  - `schemas.py` (`PublicApplicationSubmitRequest`, `ManualApplicationCreateRequest`, `PublicApplicationConfirmationResponse`, `ApplicationResponse`, `BulkResumeUploadResponse`).
  - `repository.py` (`ApplicationRepository` including live dashboard counts) & `service.py` (`ApplicationService` enforcing explicit confirmation, published-job checks, duplicate prevention, and batch processing with `needs_review` status when contact details are missing).
  - `router.py` mounted in `backend/app/main.py`:
    - `POST /api/v1/public/jobs/{job_id}/applications` (rate-limited public submission)
    - `POST /api/v1/applications/manual` (recruiter single reviewed submission)
    - `POST /api/v1/jobs/{job_id}/resumes` (recruiter single/bulk upload)
    - `GET /api/v1/applications` & `GET /api/v1/applications/{application_id}`
- Updated `backend/app/modules/dashboard/router.py` for live `total_applications`, `portal_applications`, and `manual_uploads` counts.
- Created `backend/alembic/versions/0004_candidates_and_applications.py` and updated `backend/alembic/env.py`.

#### 2. Frontend Portals (React + JavaScript)
- **Candidate Portal (`frontend/candidate-portal/`):**
  - Added `src/services/applicationsApi.js`, `src/components/application/ResumeReviewForm.jsx` (editable fields, skills chips, education/experience/projects rows, `uncertain_fields` review badges, mandatory confirmation checkbox), `src/pages/ApplyPage.jsx`, and `src/pages/ApplicationSuccessPage.jsx`.
  - Updated `src/pages/JobDetailsPage.jsx` (**Apply Now** links to `/jobs/:jobId/apply`) and `src/App.jsx`.
- **Recruiter Portal (`frontend/recruiter-portal/`):**
  - Added `src/services/applicationsApi.js`, `src/components/candidates/CandidateReviewForm.jsx`, and `src/pages/upload/ManualResumeUploadPage.jsx` (single upload + review/save, plus bulk upload with per-file status and inline "Complete & Save" for `needs_review` files).
  - Enabled **Manual Upload** (`/upload`) in `src/components/layout/DashboardLayout.jsx` and `src/App.jsx`.

#### 3. Phase 4 Verification Results
- **Backend Pytest (`backend/tests/`):** `24 passed` (`test_applications.py`, `test_auth.py`, `test_jobs.py`, `test_resumes.py`, `test_extraction.py`, `test_security.py`, `test_storage.py`).
- **Alembic Migration Check (`alembic upgrade head --sql`):** Verified `0004_candidates_and_applications` PostgreSQL DDL generation cleanly. *(Pending local run: `alembic upgrade head` against live `ats_db`.)*
- **Frontend Production Builds (`npm run build`):** Both `frontend/recruiter-portal` (`4.77s`) and `frontend/candidate-portal` (`7.67s`) built cleanly.

---

### 2026-12-16 19:20–19:35 IST — Phase 5: Candidate Management & Rule-Based Evaluation Engine (Completed)

#### 1. Backend Candidate Management, Notes, Activity Timeline & Evaluation Engine
- `backend/app/modules/candidates/`:
  - Extended `schemas.py` & `repository.py` and added `router.py` (`GET /api/v1/candidates` with search/skill/sort/pagination, `GET /api/v1/candidates/{candidate_id}` with linked applications, `PATCH /api/v1/candidates/{candidate_id}` for recruiter corrections).
- `backend/app/modules/applications/`:
  - Added `RecruiterNote` and `CandidateActivity` ORM models in `models.py` plus timeline & note schemas in `schemas.py`.
  - Updated `repository.py`, `service.py`, and `router.py` with `PATCH /api/v1/applications/{application_id}` (and `/status` alias) and `POST /api/v1/applications/{application_id}/notes`, embedding notes, activities, and `latest_evaluation`.
- `backend/app/modules/evaluation/`:
  - `models.py` (`EvaluationRuleVersion`, `EvaluationResult`, `EvaluationDetail`, `EvaluationCategory`, `CriterionStatus`).
  - `engine.py` (`evaluate_candidate_against_rules` — deterministic, skill-alias-normalized scoring across mandatory skills, minimum experience, education keywords, preferred locations, and weighted preferred skills, assigning `shortlisted`, `needs_review`, or `not_matched` with criterion explanations).
  - `schemas.py`, `repository.py`, `service.py`, and `router.py` mounted in `backend/app/main.py`:
    - `GET/PUT /api/v1/jobs/{job_id}/rules`, `GET /api/v1/jobs/{job_id}/rules/versions`
    - `POST /api/v1/jobs/{job_id}/evaluations/run`, `GET /api/v1/jobs/{job_id}/evaluations`
    - `POST /api/v1/applications/{application_id}/evaluate`, `POST /api/v1/applications/{application_id}/evaluations/override`
- Updated `backend/app/modules/dashboard/router.py` for live `shortlisted_candidates` and `needs_review_candidates` counts.
- Created `backend/alembic/versions/0005_evaluation_and_activity_tables.py` and updated `backend/alembic/env.py`.

#### 2. Recruiter Portal UI (React + JavaScript)
- Added `src/services/candidatesApi.js`, `src/services/evaluationApi.js`, and extended `src/services/applicationsApi.js`.
- Added `src/components/evaluation/EvaluationBadge.jsx` and `src/components/evaluation/JobEvaluationSection.jsx`.
- Added `src/pages/candidates/CandidatesPage.jsx`, `src/pages/candidates/CandidateDetailsPage.jsx`, `src/pages/applications/ApplicationsPage.jsx`, and `src/pages/applications/ApplicationDetailsPage.jsx`.
- Wired `JobEvaluationSection` into `src/pages/jobs/JobDetailsPage.jsx`, and enabled **Candidates** and **Applications** routes in `src/components/layout/DashboardLayout.jsx` and `src/App.jsx`.

#### 3. Phase 5 Verification Results
- **Backend Pytest (`backend/tests/`):** `28 passed` (`test_phase5.py`, `test_evaluation_engine.py`, plus all Phase 1–4 suites).
- **Alembic Migration Check (`alembic upgrade head --sql`):** Verified `0002` → `0005` PostgreSQL DDL generation cleanly. *(Pending local run: `alembic upgrade head` against live `ats_db`.)*
- **Frontend Production Builds (`npm run build`):** Both `frontend/recruiter-portal` (`3.51s`) and `frontend/candidate-portal` (`3.75s`) built cleanly.

---

### 2026-12-16 19:29–19:45 IST — Phase 6: Dashboard Analytics, Audit Logs, Docker & Production Readiness (Completed)

> **User Note:** Cloud Object Storage (`boto3` / Cloudflare R2 / AWS S3) was intentionally deferred to a later step per user instruction (`"wait lets do cloud storage afterwards"`).

#### 1. Backend Audit Logs & Analytics
- `backend/app/modules/audit/`:
  - `models.py` (`AuditLog`), `schemas.py` (`AuditLogResponse`, `AuditLogListResponse`), `repository.py`, `service.py` (`AuditService`), `router.py` (`GET /api/v1/audit-logs`).
  - Wired `AuditService.record(...)` into `auth/service.py` (`recruiter_registered`, `recruiter_logged_in`, `recruiter_logged_out`), `jobs/service.py` (`job_created`, `job_published`, `job_closed`, `job_archived`), `resumes/service.py` (`resume_downloaded`), `applications/service.py` (`application_status_changed`), and `evaluation/service.py` (`evaluation_rules_updated`, `job_evaluations_run`, `evaluation_overridden`).
- Expanded `backend/app/modules/evaluation/repository.py` (`count_effective_categories_for_org` now returns `(shortlisted, needs_review, not_matched)`).
- Updated `backend/app/modules/dashboard/router.py`:
  - `GET /api/v1/dashboard/summary` includes `not_matched_candidates` and latest 10 `recent_activities`.
  - Added `GET /api/v1/jobs/{job_id}/analytics` returning source, status, and evaluation category breakdowns.
- Created `backend/alembic/versions/0006_audit_logs_table.py`, registered `AuditLog` in `backend/alembic/env.py`, and mounted `audit_router` in `backend/app/main.py`.

#### 2. Recruiter Portal UI, Docker & Documentation
- Updated `frontend/recruiter-portal/src/pages/DashboardPage.jsx` with `Not Matched` metric card, quick actions, and live `Recent Recruiter Activities` feed.
- Updated `frontend/recruiter-portal/src/services/jobsApi.js` and `frontend/recruiter-portal/src/pages/jobs/JobDetailsPage.jsx` with Job Application Analytics summary cards.
- Added `docker-compose.yml`, `backend/Dockerfile`, `frontend/recruiter-portal/Dockerfile`, `frontend/candidate-portal/Dockerfile`.
- Added `docs/api.md`, `docs/database-schema.md`, and `docs/deployment.md`.

#### 3. Phase 6 Verification Results
- **Backend Pytest (`backend/tests/`):** `29 passed` (including `tests/api/test_phase6.py` full dual-portal E2E test, audit log verification, analytics, and org isolation).
- **Alembic Migration Check (`alembic upgrade head --sql`):** Verified full `0001` → `0006` PostgreSQL DDL generation cleanly. *(Pending local run: `.\.venv\Scripts\python.exe -m alembic upgrade head` inside `backend\` against `ats_db`.)*
- **Frontend Production Builds (`npm run build`):** Both `frontend/recruiter-portal` (`9.67s`) and `frontend/candidate-portal` (`9.09s`) built cleanly.

---

### 2026-12-17 09:55–10:00 IST — Rich-Text Job Descriptions (TipTap + Sanitization)

- **Packages Installed:**
  - `frontend/recruiter-portal`: `@tiptap/react`, `@tiptap/pm`, `@tiptap/starter-kit`, `dompurify`.
  - `frontend/candidate-portal`: `dompurify`.
- **Backend Sanitization & Validation:**
  - Added `backend/app/modules/jobs/sanitizer.py` (`sanitize_job_description` stripping unsafe tags/attributes while keeping `p`, `br`, `strong`, `b`, `em`, `i`, `u`, `h2`, `h3`, `ul`, `ol`, `li`, `blockquote`; `extract_plain_text_length`).
  - Updated `backend/app/modules/jobs/schemas.py` (`JobCreateRequest`, `JobUpdateRequest`) to sanitize HTML and validate stripped text length (`>= 10`).
  - Added `test_rich_text_job_description_sanitization_and_length_check` to `backend/tests/api/test_jobs.py`.
- **Frontend Editor & Sanitized Renderer:**
  - Added `frontend/recruiter-portal/src/components/jobs/RichTextEditor.jsx` (Word-like toolbar: Heading H2/H3, Bold, Italic, Bullet List, Numbered List, Clear Formatting, Undo/Redo) and wired it into `src/pages/jobs/JobFormPage.jsx`.
  - Added `FormattedJobDescription.jsx` (using `DOMPurify` + fallback for legacy plain text) in both `frontend/recruiter-portal/src/components/jobs/` and `frontend/candidate-portal/src/components/jobs/`, wired into both `JobDetailsPage.jsx` views.
- **Verification:**
  - **Backend Pytest (`backend/tests/`):** `30 passed` in `4.71s`.
  - **Frontend Production Builds (`npm run build`):** `recruiter-portal` (`7.63s`) and `frontend/candidate-portal` (`5.09s`) built cleanly.

---

### 2026-12-17 10:05–10:15 IST — Enhanced Education & Skill Normalization in Evaluation Engine

- **Skill Normalization (`backend/app/modules/extraction/skills_dict.py`):**
  - Expanded `SKILL_ALIASES` (`React JS`, `React-JS`, `Fast API`, `Node JS`, `SpringBoot`, `Postgre SQL`, `PowerBI`, `CI CD`, `DotNet`, etc.).
  - Added `normalize_skill_key()` with space-, hyphen-, underscore-, and mid-word-dot-insensitive canonical lookup + fallback compact normalization for custom skills (preserving `+` and `#` for `C++`/`C#`, and leading `.` for `.NET`).
- **Education Normalization & Synonym Groups (`backend/app/modules/evaluation/education_matcher.py`):**
  - Added `normalize_education_text()`, `EDUCATION_EQUIVALENCE_GROUPS`, umbrella degree expansion (`Bachelor`/`Master`), and compound degree+field matching (`_compound_keyword_matches`).
  - Handles equivalent forms seamlessly (e.g., `Btech`, `B.tech`, `B. Tech`, `B Tech`, `B.Tech`, `Bachelor of Technology`, `Bachelor of Technology in Computer Science`, `B.E.`, `B.Sc`, `BCA`, `M.Tech`, `MCA`, `MBA`, `PhD`, `CSE`/`Computer Science`) with word-boundary guards on short abbreviations.
- **Evaluation Engine (`backend/app/modules/evaluation/engine.py`):**
  - Switched `normalize_skill_token` to `normalize_skill_key` and updated education evaluation to use `match_education_keywords`.
- **Verification:**
  - Added `test_education_degree_variants_match_equivalently` and `test_skill_variants_with_spaces_dots_and_case_match` in `backend/tests/unit/test_evaluation_engine.py`.
  - **Backend Pytest (`backend/tests/`):** `32 passed` in `4.20s`.

---

### 2026-12-17 10:38–10:42 IST — Skill Boundary Fix & Local Resume Parse Benchmark

- **Skill Regex Fix (`backend/app/modules/extraction/skills_dict.py`):**
  - Added `_build_skill_pattern()` so `.js` / `.ts` suffixes (e.g., `React.js`, `Next.js`) do not falsely trigger standalone `js` / `ts` aliases.
- **Measured Local Benchmark (`benchmark_ats.py`, 8 synthetic PDF/DOCX resumes & 20-resume batch):**
  - Single resume parse & normalization: **4.90 ms median** (`20.76 ms` max).
  - 20-resume parse + rule evaluation batch: **129.65 ms** (~0.13 s).
  - Skill recall: **44/44 (100.0%)** with `1` false positive (`97.8%` precision); contact field exact hits: **8/8**.
  - **Backend Pytest (`backend/tests/`):** `32 passed` in `4.43s`.

---

## Deferred / Optional Future Work

- **Cloud Object Storage (`CloudResumeStorage`):** Implement `boto3`-based Cloudflare R2 / AWS S3 provider in `backend/app/storage/cloud_storage.py` when ready for cloud deployment.

# ATS Application --- Architecture & Application Flow

**Document:** `architecture.md`\
**Project:** Rule-Based Applicant Tracking System (ATS)\
**Version:** 1.0\
**Status:** Initial architecture\
**Architecture principle:** Two separate frontends, one shared backend,
one shared database.

------------------------------------------------------------------------

## 1. Project Overview

The application is a rule-based Applicant Tracking System that supports
two types of users and two ways of adding candidates.

1.  **Candidate Portal (public):** Candidates browse published jobs,
    upload a resume, review the information extracted from it, complete
    any missing details, and submit an application.
2.  **Recruiter Portal (private):** Recruiters sign up or log in, create
    and publish jobs, view applications, upload resumes manually,
    evaluate candidates using configurable rules, and manage
    shortlisting.

Both portals communicate with the same FastAPI backend. The backend owns
authentication, authorization, job and application workflows, resume
processing, file storage, evaluation, and database access.

### Core design decisions

-   Keep the Candidate Portal and Recruiter Portal as separate frontend
    applications.
-   Use one shared backend API and one PostgreSQL database.
-   Do not require candidate accounts for the initial public application
    flow.
-   Require recruiter authentication for all recruiter workspace
    operations.
-   Extract resume data first; let the candidate or recruiter review it
    before saving the application.
-   Keep resume storage behind a storage interface so local storage can
    be replaced with cloud object storage later.
-   Use deterministic, rule-based evaluation. Do not depend on an AI/LLM
    service for the initial version.

------------------------------------------------------------------------

## 2. High-Level Architecture

``` mermaid
flowchart TB
    Candidate[Candidate]
    Recruiter[Recruiter]

    subgraph Frontends
        CP[Candidate Portal<br/>Public React App]
        RP[Recruiter Portal<br/>Private React App]
    end

    subgraph Backend[Shared FastAPI Backend]
        API[API Router]
        AUTH[Authentication & Authorization]
        JOB[Job Management]
        APP[Application Management]
        RESUME[Resume Upload & Parsing]
        EVAL[Rule-Based Evaluation]
        STORAGE[File Storage Service]
    end

    DB[(PostgreSQL)]
    FILES[(Local Resume Storage<br/>Phase 1)]
    CLOUD[(Cloud Object Storage<br/>Phase 2: R2 / S3)]

    Candidate --> CP
    Recruiter --> RP
    CP --> API
    RP --> API
    API --> AUTH
    API --> JOB
    API --> APP
    API --> RESUME
    API --> EVAL
    RESUME --> STORAGE
    STORAGE --> FILES
    STORAGE -. Future configuration .-> CLOUD
    AUTH --> DB
    JOB --> DB
    APP --> DB
    RESUME --> DB
    EVAL --> DB
```

### Component responsibilities

  -----------------------------------------------------------------------
  Component                           Responsibility
  ----------------------------------- -----------------------------------
  Candidate Portal                    Public job listings, resume upload,
                                      auto-fill review, application
                                      submission

  Recruiter Portal                    Recruiter registration/login,
                                      dashboard, jobs, candidates,
                                      applications, evaluation

  FastAPI Backend                     Central API and business logic for
                                      both portals

  Authentication service              Recruiter signup, login, password
                                      verification, token/session
                                      handling

  Authorization layer                 Protect recruiter routes and
                                      enforce role/ownership permissions

  Resume service                      Validate, store, extract,
                                      normalize, and return resume data

  Application service                 Create and manage candidate
                                      applications and their status

  Evaluation service                  Apply configured rules and
                                      calculate explainable scores

  PostgreSQL                          Store recruiters, jobs, candidates,
                                      applications, extracted data,
                                      evaluations, and audit records

  Storage service                     Store and retrieve resume files
                                      without coupling business logic to
                                      a specific storage provider
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 3. Application Flows

### 3.1 Candidate application flow --- public careers page

Candidates do not need a recruiter account to apply.

``` mermaid
flowchart TD
    A[Candidate opens Careers Page] --> B[Browse Published Jobs]
    B --> C[Open Job Details]
    C --> D[Click Apply]
    D --> E[Upload PDF or DOCX Resume]
    E --> F[Backend validates file]
    F --> G[Extract resume text and fields]
    G --> H[Return extracted data to form]
    H --> I[Candidate reviews and edits fields]
    I --> J{Candidate confirms?}
    J -- No --> I
    J -- Yes --> K[Submit Application]
    K --> L[Backend saves candidate and application]
    L --> M[Recruiter can view application]
```

**Detailed steps**

1.  Candidate visits the public careers page.
2.  Frontend requests published jobs from the backend.
3.  Candidate opens a job and selects **Apply**.
4.  Candidate uploads a PDF or DOCX resume.
5.  Backend checks file extension, MIME type, file size, and upload
    validity.
6.  Resume service extracts text using the relevant parser:
    -   PDF: PyMuPDF
    -   DOCX: `python-docx`
7.  A deterministic extraction layer identifies available fields, such
    as:
    -   Full name
    -   Email address
    -   Phone number
    -   Skills
    -   Education
    -   Work experience
    -   Projects
8.  Backend returns the extracted fields to the frontend. The
    application is not submitted at this stage.
9.  Candidate reviews and edits the fields, including any information
    that could not be extracted.
10. Candidate confirms and submits the application.
11. Backend validates the submitted data and saves the
    candidate/application records.
12. The application becomes visible in the recruiter workspace.

**Important:** Resume extraction is a pre-fill step, not an application
submission step. The candidate must explicitly submit the reviewed form.

### 3.2 Recruiter authentication flow

``` mermaid
flowchart TD
    A[Recruiter opens Recruiter Portal] --> B{Has an account?}
    B -- No --> C[Sign Up]
    C --> D[Validate details]
    D --> E[Hash password]
    E --> F[Create recruiter record]
    F --> G[Sign In]
    B -- Yes --> G
    G --> H[Verify credentials]
    H --> I{Credentials valid?}
    I -- No --> J[Show login error]
    I -- Yes --> K[Issue secure auth token/session]
    K --> L[Open Recruiter Dashboard]
    L --> M[Send token/session with protected API requests]
    M --> N[Backend authenticates and authorizes request]
```

**Authentication requirements**

-   Recruiter passwords must be hashed using Argon2 or bcrypt. Never
    store plain-text passwords.
-   Login credentials must be verified on the backend.
-   Protected API requests must be authenticated.
-   Use secure, HTTP-only cookies for a browser-based session where
    practical, or securely handle short-lived access tokens and refresh
    tokens.
-   Logout must invalidate the session or refresh token according to the
    selected authentication design.
-   Apply rate limits to signup/login endpoints and avoid revealing
    whether a particular email is registered.

### 3.3 Recruiter job-management flow

``` mermaid
flowchart TD
    A[Recruiter logs in] --> B[Open Jobs]
    B --> C[Create or Edit Job]
    C --> D[Enter title, description, skills and criteria]
    D --> E[Save as Draft]
    E --> F{Ready to publish?}
    F -- No --> C
    F -- Yes --> G[Publish Job]
    G --> H[Job appears on Candidate Portal]
    H --> I[Receive applications]
    I --> J[Recruiter reviews applicants]
```

A recruiter can create, edit, publish, close, and archive jobs, subject
to authorization rules. Only published and open jobs should appear on
the public careers page.

### 3.4 Recruiter manual resume-upload flow

``` mermaid
flowchart TD
    A[Recruiter logs in] --> B[Open Candidate/Application Workspace]
    B --> C[Choose Manual Resume Upload]
    C --> D[Select job, if applicable]
    D --> E[Upload PDF or DOCX]
    E --> F[Validate and store file]
    F --> G[Extract resume fields]
    G --> H[Show extracted information for review]
    H --> I[Recruiter corrects missing or incorrect data]
    I --> J[Save candidate/application]
    J --> K[Candidate appears in recruiter workspace]
```

Manual uploads must be associated with the recruiter who uploaded them
and, where applicable, the selected job. The backend should record the
upload source as `recruiter_upload`, distinct from `candidate_portal`.

### 3.5 Candidate evaluation and shortlisting flow

``` mermaid
flowchart TD
    A[Application is available] --> B[Recruiter opens application]
    B --> C[Review resume and application details]
    C --> D[Run rule-based evaluation]
    D --> E[Calculate criterion scores]
    E --> F[Calculate overall score]
    F --> G[Save score and evaluation breakdown]
    G --> H[Recruiter reviews result]
    H --> I{Recruiter decision}
    I -- Shortlist --> J[Mark as Shortlisted]
    I -- Reject --> K[Mark as Rejected]
    I -- Hold --> L[Mark as On Hold]
    I -- Further review --> M[Keep in Review]
```

Evaluation should be deterministic and explainable. Store the rule
version, criteria, individual criterion results, and overall score so
recruiters can understand why a candidate received a score. A score
should support recruiter decision-making, not silently make a final
hiring decision.

------------------------------------------------------------------------

## 4. Frontend Architecture

The frontend is split into two independent applications. They may live
in one repository (monorepo) while being built and deployed separately.

### 4.1 Candidate Portal

**Purpose:** Public-facing careers and application experience.

Main pages:

-   Careers / job listing page
-   Job details page
-   Apply page
-   Resume upload component
-   Application form with extracted values
-   Application submission confirmation page

Candidate Portal rules:

-   No recruiter dashboard routes.
-   No recruiter signup/login requirement for public job applications.
-   Only show jobs that are published and open.
-   Validate form fields on the client for usability and again on the
    backend for security.
-   Do not expose private recruiter or internal evaluation information.

### 4.2 Recruiter Portal

**Purpose:** Private recruitment workspace.

Main pages:

-   Recruiter signup
-   Recruiter login
-   Dashboard
-   Job list and job editor
-   Applications list
-   Candidate/application details
-   Manual resume upload
-   Evaluation results
-   Shortlist and status management
-   Recruiter profile/settings (as required)

Recruiter Portal rules:

-   Require authentication for all workspace pages.
-   Use route guards for user experience, but never rely on frontend
    guards as the security boundary.
-   The backend must independently authenticate and authorize every
    protected request.
-   Do not store passwords or sensitive credentials in browser storage.

### 4.3 Frontend technology

  Technology       Usage
  ---------------- ----------------------------------------------
  React            Component-based UI
  TypeScript       Type safety
  Vite             Frontend development and build tooling
  Tailwind CSS     Styling
  Zustand          Small shared client-side state, where needed
  TanStack Query   API data fetching, caching, and mutations
  React Router     Frontend routing
  Zod (optional)   Client-side schema validation
  Fetch or Axios   HTTP communication with backend

------------------------------------------------------------------------

## 5. Backend Architecture

Use a modular FastAPI application. Keep HTTP routing, business logic,
database access, and infrastructure integrations separated.

### Backend layers

1.  **API layer:** Defines endpoints, request/response schemas,
    dependencies, and HTTP status codes.
2.  **Service layer:** Implements business workflows, such as creating
    an application or evaluating a candidate.
3.  **Repository/data-access layer:** Reads and writes database records.
4.  **Model layer:** Defines SQLAlchemy database models.
5.  **Schema layer:** Defines Pydantic request and response models.
6.  **Infrastructure layer:** Handles file storage, resume parsing,
    email, background jobs, and other external integrations.
7.  **Core layer:** Configuration, database connection, security
    utilities, and shared dependencies.

### Backend request flow

``` mermaid
flowchart LR
    FE[React Frontend] --> ROUTER[FastAPI Router]
    ROUTER --> DEP[Dependencies<br/>Auth and Validation]
    DEP --> SERVICE[Service Layer]
    SERVICE --> REPO[Repository Layer]
    REPO --> DB[(PostgreSQL)]
    SERVICE --> INFRA[Infrastructure Services]
    INFRA --> STORAGE[Resume Storage]
    INFRA --> PARSER[Resume Parser]
```

### Example: application submission

1.  Candidate Portal sends the reviewed application form to the
    application endpoint.
2.  FastAPI validates the request using a Pydantic schema.
3.  Application service checks that the job exists and is open.
4.  Service validates the candidate/application data and associates the
    stored resume.
5.  Repository creates the required database records in a transaction.
6.  API returns an application reference and submission status.

------------------------------------------------------------------------

## 6. Suggested Repository and Folder Structure

A monorepo keeps both frontend applications and the backend in one
repository while preserving clear boundaries.

``` text
ats-platform/
│
├── README.md
├── architecture.md
├── .gitignore
├── .env.example
├── docker-compose.yml
│
├── frontend/
│   │
│   ├── candidate-portal/
│   │   ├── public/
│   │   ├── src/
│   │   │   ├── assets/
│   │   │   ├── components/
│   │   │   │   ├── common/
│   │   │   │   ├── jobs/
│   │   │   │   └── application/
│   │   │   ├── pages/
│   │   │   │   ├── CareersPage.tsx
│   │   │   │   ├── JobDetailsPage.tsx
│   │   │   │   ├── ApplyPage.tsx
│   │   │   │   └── ApplicationSuccessPage.tsx
│   │   │   ├── services/
│   │   │   │   ├── apiClient.ts
│   │   │   │   ├── jobsApi.ts
│   │   │   │   └── applicationsApi.ts
│   │   │   ├── hooks/
│   │   │   ├── types/
│   │   │   ├── utils/
│   │   │   ├── App.tsx
│   │   │   └── main.tsx
│   │   ├── package.json
│   │   └── vite.config.ts
│   │
│   └── recruiter-portal/
│       ├── public/
│       ├── src/
│       │   ├── assets/
│       │   ├── components/
│       │   │   ├── common/
│       │   │   ├── layout/
│       │   │   ├── jobs/
│       │   │   ├── candidates/
│       │   │   └── applications/
│       │   ├── pages/
│       │   │   ├── auth/
│       │   │   │   ├── SignupPage.tsx
│       │   │   │   └── LoginPage.tsx
│       │   │   ├── DashboardPage.tsx
│       │   │   ├── JobsPage.tsx
│       │   │   ├── JobFormPage.tsx
│       │   │   ├── ApplicationsPage.tsx
│       │   │   ├── CandidateDetailsPage.tsx
│       │   │   └── ManualResumeUploadPage.tsx
│       │   ├── services/
│       │   │   ├── apiClient.ts
│       │   │   ├── authApi.ts
│       │   │   ├── jobsApi.ts
│       │   │   ├── applicationsApi.ts
│       │   │   └── candidatesApi.ts
│       │   ├── hooks/
│       │   ├── stores/
│       │   ├── routes/
│       │   │   └── ProtectedRoute.tsx
│       │   ├── types/
│       │   ├── utils/
│       │   ├── App.tsx
│       │   └── main.tsx
│       ├── package.json
│       └── vite.config.ts
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── router.py
│   │   │   └── v1/
│   │   │       ├── auth.py
│   │   │       ├── jobs.py
│   │   │       ├── resumes.py
│   │   │       ├── candidates.py
│   │   │       ├── applications.py
│   │   │       ├── evaluations.py
│   │   │       └── recruiters.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── security.py
│   │   │   ├── dependencies.py
│   │   │   └── exceptions.py
│   │   ├── models/
│   │   │   ├── recruiter.py
│   │   │   ├── job.py
│   │   │   ├── candidate.py
│   │   │   ├── resume.py
│   │   │   ├── application.py
│   │   │   ├── evaluation.py
│   │   │   └── audit_log.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── recruiter.py
│   │   │   ├── job.py
│   │   │   ├── resume.py
│   │   │   ├── candidate.py
│   │   │   ├── application.py
│   │   │   └── evaluation.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── job_service.py
│   │   │   ├── resume_service.py
│   │   │   ├── candidate_service.py
│   │   │   ├── application_service.py
│   │   │   └── evaluation_service.py
│   │   ├── repositories/
│   │   │   ├── recruiter_repository.py
│   │   │   ├── job_repository.py
│   │   │   ├── candidate_repository.py
│   │   │   ├── resume_repository.py
│   │   │   ├── application_repository.py
│   │   │   └── evaluation_repository.py
│   │   ├── resume_parser/
│   │   │   ├── base.py
│   │   │   ├── pdf_parser.py
│   │   │   ├── docx_parser.py
│   │   │   ├── field_extractor.py
│   │   │   └── normalizer.py
│   │   ├── storage/
│   │   │   ├── base.py
│   │   │   ├── local_storage.py
│   │   │   └── cloud_storage.py
│   │   └── utils/
│   ├── migrations/
│   ├── tests/
│   │   ├── api/
│   │   ├── services/
│   │   └── unit/
│   ├── uploads/
│   │   └── resumes/
│   │       └── .gitkeep
│   ├── requirements.txt
│   └── alembic.ini
│
└── docs/
    ├── api.md
    ├── database-schema.md
    └── deployment.md
```

**Structure notes**

-   `candidate-portal` and `recruiter-portal` are separate deployable
    frontend apps.
-   `api/v1` contains HTTP endpoints only; business logic belongs in
    `services`.
-   `repositories` isolate database queries from business workflows.
-   `resume_parser` contains file-type-specific text extraction and
    field extraction.
-   `storage` hides whether files are stored locally or in cloud object
    storage.
-   `uploads/resumes` is a local development directory. It must not be
    committed with real resumes.
-   Use Alembic migrations to version database schema changes.
-   The `cloud_storage.py` implementation can be added when cloud
    storage is introduced; Phase 1 can use `local_storage.py`.

------------------------------------------------------------------------

## 7. Technology Stack

### Frontend

  Area           Technology       Reason / responsibility
  -------------- ---------------- -------------------------------------------
  UI framework   React            Build both portals
  Language       TypeScript       Safer, maintainable frontend code
  Build tool     Vite             Fast development and production builds
  Styling        Tailwind CSS     Consistent responsive UI
  Routing        React Router     Separate public and protected page routes
  Server state   TanStack Query   API fetching, caching, and mutations
  Client state   Zustand          Small shared UI state where needed
  Validation     Zod (optional)   Client-side form validation

### Backend

  -----------------------------------------------------------------------
  Area                    Technology              Reason / responsibility
  ----------------------- ----------------------- -----------------------
  API framework           Python FastAPI          REST API for both
                                                  portals

  Validation              Pydantic                Validate requests and
                                                  responses

  ORM                     SQLAlchemy              Database models and
                                                  queries

  Migrations              Alembic                 Version-controlled
                                                  schema changes

  Authentication          JWT or secure           Recruiter
                          session-based           authentication
                          authentication          

  Password hashing        Argon2 or bcrypt        Secure password storage

  PDF extraction          PyMuPDF                 Extract text from PDF
                                                  resumes

  DOCX extraction         python-docx             Extract text from DOCX
                                                  resumes

  Testing                 Pytest                  Unit and API tests

  ASGI server             Uvicorn                 Run the FastAPI
                                                  application
  -----------------------------------------------------------------------

### Database and storage

  Area                  Phase 1                   Future phase
  --------------------- ------------------------- -------------------------
  Relational database   PostgreSQL                Managed PostgreSQL
  Resume files          Local private directory   Cloudflare R2 or AWS S3
  File metadata         PostgreSQL                PostgreSQL
  Database migrations   Alembic                   Alembic

### Optional supporting technologies

  -----------------------------------------------------------------------
  Technology                          When to introduce it
  ----------------------------------- -----------------------------------
  Redis                               Caching, rate limiting, or job
                                      coordination when needed

  Celery or ARQ                       Background resume processing or
                                      email tasks if processing becomes
                                      asynchronous

  Docker                              Reproducible local development and
                                      deployment

  CI pipeline                         Automated linting, tests, and
                                      deployment checks
  -----------------------------------------------------------------------

Do not add Redis or a background-task system just for the sake of using
them. Begin with a synchronous resume-processing flow if performance is
acceptable, then introduce background processing when measured workload
requires it.

------------------------------------------------------------------------

## 8. Resume Processing and Storage Design

### 8.1 Resume processing pipeline

``` mermaid
flowchart TD
    A[Receive uploaded file] --> B[Validate extension, MIME type and size]
    B --> C[Generate safe unique file name]
    C --> D[Store file through Storage Service]
    D --> E[Select parser by file type]
    E --> F[Extract raw text]
    F --> G[Extract structured fields]
    G --> H[Normalize values]
    H --> I[Return extracted data for review]
    I --> J[Save application only after confirmation]
```

The extraction implementation should be modular:

-   `pdf_parser.py`: extract text from PDF.
-   `docx_parser.py`: extract text from DOCX.
-   `field_extractor.py`: identify names, emails, phone numbers, skills,
    education, experience, and projects using deterministic parsing
    rules.
-   `normalizer.py`: normalize extracted values and produce a consistent
    response schema.

Extraction can be incomplete or incorrect. The UI must clearly allow
users to edit the returned values.

### 8.2 Storage abstraction

Application services should not directly read or write filesystem paths.
They should call a storage interface.

Example interface:

``` python
from typing import Protocol, BinaryIO

class ResumeStorage(Protocol):
    def save(self, file: BinaryIO, filename: str) -> str:
        ...

    def delete(self, storage_key: str) -> None:
        ...

    def get_file(self, storage_key: str) -> BinaryIO:
        ...
```

Phase 1 implementation: `LocalResumeStorage`.

Future implementation: `CloudResumeStorage` using Cloudflare R2 or AWS
S3.

The database should store a storage key or relative path and metadata,
not the resume file's binary content. Avoid exposing a public URL for
private resume files. Downloads should go through an authorized backend
endpoint or a short-lived signed URL.

### 8.3 Upload security

-   Allow only supported file formats (initially PDF and DOCX).
-   Enforce a configurable maximum file size.
-   Validate file content and MIME type; do not trust the filename or
    browser-provided content type alone.
-   Generate server-side unique filenames; do not use user-supplied
    filenames as filesystem paths.
-   Store files outside the public frontend/static directory.
-   Prevent path traversal and overwrite attacks.
-   Apply authorization checks before recruiter access to private
    resumes.
-   Consider malware scanning before production use.
-   Do not commit uploaded resumes or secrets to source control.

------------------------------------------------------------------------

## 9. Authentication and Authorization

### Authentication

Authentication answers: **Who is making this request?**

For the initial version:

-   Recruiters register using the recruiter signup page.
-   Backend hashes the password and creates the recruiter record.
-   Recruiters log in using their credentials.
-   Backend verifies credentials and creates a session or issues tokens.
-   Protected API requests include the authenticated session/token.

Candidates using the public careers page do not need recruiter
authentication. Public application endpoints must still have validation,
rate limiting, and abuse protection.

### Authorization

Authorization answers: **What is this authenticated user allowed to
do?**

Examples:

  Action                        Candidate/public           Authenticated recruiter
  --------------------------- ------------------ ---------------------------------
  View published jobs                        Yes                               Yes
  Submit an application                      Yes   Not required for candidate flow
  Create or edit jobs                         No       Yes, subject to permissions
  View all applications                       No       Yes, subject to permissions
  Upload a resume manually                    No                               Yes
  View private resumes                        No       Yes, subject to permissions
  Change application status                   No       Yes, subject to permissions

A logged-in recruiter must not automatically gain access to every
resource if the product later supports multiple organizations or
recruiter roles. Enforce ownership/tenant boundaries at the backend and
database-query level when those features are introduced.

------------------------------------------------------------------------

## 10. Database Design --- Initial Entities

The following are the main proposed entities. Exact columns,
constraints, and relationships should be finalized in the database
schema design.

  -----------------------------------------------------------------------
  Entity                              Purpose
  ----------------------------------- -----------------------------------
  `recruiters`                        Recruiter account and
                                      authentication information

  `jobs`                              Job details, status, requirements,
                                      and evaluation criteria

  `candidates`                        Candidate contact and profile
                                      information

  `resumes`                           File metadata, storage key,
                                      original filename, and upload
                                      source

  `applications`                      Candidate-to-job application and
                                      recruitment status

  `evaluations`                       Overall evaluation result and
                                      rule/version information

  `evaluation_details`                Individual criterion scores and
                                      explanations

  `audit_logs`                        Important recruiter actions and
                                      status changes
  -----------------------------------------------------------------------

### Relationship overview

``` mermaid
erDiagram
    RECRUITERS ||--o{ JOBS : creates
    JOBS ||--o{ APPLICATIONS : receives
    CANDIDATES ||--o{ APPLICATIONS : submits
    CANDIDATES ||--o{ RESUMES : has
    APPLICATIONS ||--o{ EVALUATIONS : has
    EVALUATIONS ||--o{ EVALUATION_DETAILS : contains
    RECRUITERS ||--o{ AUDIT_LOGS : performs
```

A candidate may apply to multiple jobs. An application connects one
candidate to one job. Resume records should preserve the association
with the relevant candidate/application and the file's storage metadata.
The exact relationship between resumes and applications should support
retaining the resume version used for a particular application.

------------------------------------------------------------------------

## 11. Initial API Design

Use a versioned API prefix such as `/api/v1`.

### Authentication

  Method   Endpoint                Access          Purpose
  -------- ----------------------- --------------- ------------------------
  POST     `/api/v1/auth/signup`   Public          Recruiter registration
  POST     `/api/v1/auth/login`    Public          Recruiter login
  POST     `/api/v1/auth/logout`   Authenticated   End recruiter session
  GET      `/api/v1/auth/me`       Authenticated   Get current recruiter

### Public jobs and candidate applications

  --------------------------------------------------------------------------------------
  Method            Endpoint                         Access            Purpose
  ----------------- -------------------------------- ----------------- -----------------
  GET               `/api/v1/public/jobs`            Public            List
                                                                       published/open
                                                                       jobs

  GET               `/api/v1/public/jobs/{job_id}`   Public            Get job details

  POST              `/api/v1/public/resumes/parse`   Public, protected Upload and
                                                     against abuse     extract resume
                                                                       fields

  POST              `/api/v1/public/applications`    Public, protected Submit reviewed
                                                     against abuse     application
  --------------------------------------------------------------------------------------

### Recruiter jobs and applications

  -------------------------------------------------------------------------------------------------------------
  Method            Endpoint                                           Access            Purpose
  ----------------- -------------------------------------------------- ----------------- ----------------------
  GET               `/api/v1/jobs`                                     Recruiter         List
                                                                                         recruiter-accessible
                                                                                         jobs

  POST              `/api/v1/jobs`                                     Recruiter         Create job

  GET               `/api/v1/jobs/{job_id}`                            Recruiter         Get job

  PATCH             `/api/v1/jobs/{job_id}`                            Recruiter         Update job

  POST              `/api/v1/jobs/{job_id}/publish`                    Recruiter         Publish job

  GET               `/api/v1/applications`                             Recruiter         List applications

  GET               `/api/v1/applications/{application_id}`            Recruiter         Get application
                                                                                         details

  PATCH             `/api/v1/applications/{application_id}/status`     Recruiter         Update application
                                                                                         status

  POST              `/api/v1/resumes/parse`                            Recruiter         Parse a manually
                                                                                         uploaded resume

  POST              `/api/v1/applications/manual`                      Recruiter         Create application
                                                                                         from manual upload

  POST              `/api/v1/applications/{application_id}/evaluate`   Recruiter         Run rule-based
                                                                                         evaluation
  -------------------------------------------------------------------------------------------------------------

These endpoints are an initial contract proposal. Request/response
schemas, pagination, filtering, error formats, and permission checks
should be documented before implementation.

------------------------------------------------------------------------

## 12. Security and Privacy

-   Store secrets in environment variables or a secrets manager; commit
    only `.env.example`.
-   Hash passwords using a modern password-hashing algorithm.
-   Use HTTPS in deployed environments.
-   Configure CORS for the two known frontend origins.
-   Protect recruiter endpoints with backend authentication and
    authorization.
-   Validate all request data on the backend.
-   Apply upload limits and file validation.
-   Keep resume files private and restrict access.
-   Use parameterized ORM/database operations.
-   Add rate limiting to login, resume parsing, and public application
    endpoints.
-   Record security-relevant and recruitment-related actions in audit
    logs.
-   Define retention and deletion policies for candidate personal data
    and uploaded resumes.
-   Avoid logging passwords, tokens, resume contents, or unnecessary
    personal data.

------------------------------------------------------------------------

## 13. Development and Deployment Environments

### Phase 1 --- Local development

``` text
Candidate Portal  -> localhost frontend port
Recruiter Portal  -> localhost frontend port
FastAPI Backend   -> localhost:8000
PostgreSQL        -> local database/container
Resume Files      -> backend/uploads/resumes/
```

Use environment variables for database connection strings, allowed
frontend origins, upload limits, storage directory, and authentication
configuration.

Example `.env.example`:

``` env
APP_ENV=development
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/ats_db
SECRET_KEY=replace_with_a_secure_random_value
ACCESS_TOKEN_EXPIRE_MINUTES=30
RESUME_STORAGE_BACKEND=local
RESUME_UPLOAD_DIR=./uploads/resumes
MAX_RESUME_SIZE_MB=5
CANDIDATE_PORTAL_ORIGIN=http://localhost:5173
RECRUITER_PORTAL_ORIGIN=http://localhost:5174
```

These values are examples only. Use local secrets and never commit a
real `.env` file.

### Phase 2 --- Cloud deployment

-   Deploy the Candidate Portal and Recruiter Portal as separate
    frontend applications.
-   Deploy the FastAPI backend behind HTTPS.
-   Use managed PostgreSQL.
-   Replace local resume storage with Cloudflare R2 or AWS S3 through
    the storage interface.
-   Configure private buckets, access policies, and short-lived signed
    downloads where appropriate.
-   Configure production secrets, backups, monitoring, and application
    logs.
-   Keep the application code independent of the selected storage
    provider.

------------------------------------------------------------------------

## 14. Testing Strategy

  -----------------------------------------------------------------------
  Test level                          What to verify
  ----------------------------------- -----------------------------------
  Unit tests                          Field extraction, normalization,
                                      scoring rules, password utilities

  API tests                           Signup/login, public jobs, resume
                                      parsing, application submission,
                                      recruiter endpoints

  Authorization tests                 Unauthenticated access is rejected;
                                      recruiters cannot access
                                      unauthorized resources

  File tests                          Invalid extensions, oversized
                                      files, malformed documents,
                                      duplicate filenames

  Integration tests                   Resume storage, PostgreSQL
                                      persistence, complete application
                                      workflow

  Frontend tests                      Form validation, resume auto-fill
                                      review, protected recruiter routes

  End-to-end tests                    Candidate applies successfully;
                                      recruiter reviews and manages the
                                      application
  -----------------------------------------------------------------------

Important test cases include a resume with missing contact details, a
resume with multiple sections, a malformed PDF/DOCX, a candidate
abandoning the form before submission, and a recruiter attempting to
access another recruiter's restricted resource.

------------------------------------------------------------------------

## 15. Implementation Roadmap

### Phase 1 --- Foundation and recruiter authentication

1.  Create the repository and frontend/backend project structure.
2.  Set up FastAPI and PostgreSQL.
3.  Configure SQLAlchemy and Alembic.
4.  Create the recruiter database model.
5.  Implement recruiter signup and password hashing.
6.  Implement login and logout.
7.  Add authentication dependencies and protected routes.
8.  Build Recruiter Portal signup and login pages.
9.  Build a protected recruiter dashboard shell.
10. Add tests for authentication and authorization.

**Phase 1 completion criteria:** A recruiter can register, log in, log
out, and access the protected dashboard. Unauthenticated users cannot
access recruiter-only APIs.

### Phase 2 --- Jobs and public careers page

1.  Implement job database model and APIs.
2.  Build recruiter job creation/editing pages.
3.  Implement draft, published, and closed job states.
4.  Build public careers listing and job details pages.
5.  Verify that only published/open jobs are visible publicly.

### Phase 3 --- Resume upload and auto-fill

1.  Implement private local resume storage.
2.  Add PDF and DOCX validation.
3.  Implement PDF and DOCX text extraction.
4.  Implement deterministic field extraction and normalization.
5.  Build candidate resume upload and review form.
6.  Save the application only after candidate confirmation.
7.  Add recruiter manual resume upload and review.

### Phase 4 --- Applications and evaluation

1.  Build recruiter application list and detail pages.
2.  Implement application status management.
3.  Implement configurable rule-based evaluation.
4.  Store scores and criterion-level explanations.
5.  Add shortlisting and audit logs.

### Phase 5 --- Production readiness

1.  Add stronger monitoring, rate limits, and operational logging.
2.  Add cloud object storage implementation.
3.  Move to managed PostgreSQL and production deployment.
4.  Configure backups, retention, and deletion processes.
5.  Run security, integration, and end-to-end testing.

------------------------------------------------------------------------

## 16. Key Architecture Rules

1.  **Two frontends, one backend:** Do not create separate backend
    implementations for candidates and recruiters.
2.  **Backend is the security boundary:** Frontend route guards improve
    navigation but do not replace backend authorization.
3.  **Review before saving:** Resume extraction must not automatically
    submit an application.
4.  **Storage abstraction:** Business logic must not depend on local
    filesystem paths or a specific cloud provider.
5.  **Private resume files:** Resume files must never be served from a
    public static directory.
6.  **Rule-based evaluation:** Keep evaluation deterministic, testable,
    and explainable.
7.  **Modular backend:** Keep routes, schemas, services, repositories,
    models, parsers, and storage responsibilities separate.
8.  **Build incrementally:** Complete recruiter authentication and the
    protected dashboard before implementing the rest of the recruitment
    workflow.

------------------------------------------------------------------------

## 17. Open Decisions Before Production

The following decisions can remain configurable during early development
but should be finalized before production:

-   Whether recruiter signup is open or restricted by an
    invitation/admin approval.
-   Whether the first release supports one recruiter workspace or
    multiple organizations/tenants.
-   Whether authentication uses secure cookie sessions or access/refresh
    tokens.
-   Maximum resume upload size and retention period.
-   Whether candidate application confirmation emails are required.
-   Exact evaluation criteria, weights, thresholds, and rule-versioning
    process.
-   Whether duplicate candidate detection is based on email, phone, or
    both.
-   Whether resume parsing remains synchronous or moves to a background
    worker based on performance testing.

------------------------------------------------------------------------

**End of document**

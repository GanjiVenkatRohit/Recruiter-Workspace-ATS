# PROJECT REQUIREMENTS DOCUMENT (PRD)

# Recruiter Workspace – Rule-Based Applicant Tracking System (ATS)

**Document Version:** 2.0  
**Status:** Updated Product Requirements  
**Product Type:** Web-based Recruitment Management Application  
**Architecture:** Dual-Portal Application  
**Implementation:** Traditional software development – No AI/ML in initial release

---

# 1. Executive Summary

Recruiter Workspace is a web-based Applicant Tracking System (ATS) designed to simplify recruitment by managing job openings, candidate applications, resume processing, candidate evaluation, and shortlisting.

The application supports two independent ways of adding candidates:

1. **Candidate Self-Application:** Candidates visit a public careers page, browse published jobs, upload their resumes, and apply. The system extracts relevant information from their resumes and automatically populates the application form. Candidates can review and correct the information before submitting.
2. **Recruiter Manual Upload:** Recruiters log in to a private dashboard, create and manage jobs, manually upload individual or multiple resumes, review extracted candidate information, and manage the recruitment process.

Both workflows use the same backend services, database, resume-processing pipeline, and candidate management system.

The initial release uses conventional document parsing, Python-based extraction, configurable skills dictionaries, and deterministic business rules.

**The initial release will not use generative AI, LLMs, machine learning, embeddings, vector databases, or AI-based candidate ranking.**

## 1.1 Product Vision

Build a reliable recruitment platform that connects candidate applications and recruiter operations through a centralized system.

The platform should reduce repetitive application form filling, simplify resume management, and help recruiters evaluate candidates using transparent and configurable rules.

## 1.2 Primary Objectives

1. Provide a public careers page where candidates can browse published jobs.
2. Allow candidates to apply for jobs without recruiter authentication.
3. Automatically extract candidate information from uploaded resumes.
4. Populate application forms using extracted information.
5. Allow candidates to review and correct extracted information before submission.
6. Provide recruiter signup and login functionality.
7. Provide a private recruiter dashboard.
8. Allow recruiters to create, edit, publish, close, and archive jobs.
9. Allow recruiters to upload resumes manually.
10. Maintain centralized candidate profiles and job applications.
11. Configure job-specific evaluation criteria.
12. Evaluate candidates using deterministic rules.
13. Generate explainable candidate shortlists.
14. Maintain application history, recruiter notes, and audit logs.
15. Support local file storage initially and cloud object storage during deployment.

## 1.3 Success Measures

- Candidates can apply without manually entering all resume information.
- Recruiters can manage candidates from both application sources.
- Resume extraction results can be reviewed and corrected.
- Recruiters can evaluate candidates consistently.
- Unauthorized users cannot access private recruiter functionality or candidate resumes.
- Candidate information and application records remain consistent across both portals.

---

# 2. Product Architecture

The application will contain two separate frontend interfaces connected to one shared backend.

## 2.1 Candidate Portal – Public Careers Page

**Purpose:** Allow candidates to discover job openings and submit applications.

The candidate portal does not require recruiter authentication.

### Main features

- Public careers page.
- Published job listings.
- Job search and filtering.
- Individual job details.
- Resume upload.
- Automatic resume information extraction.
- Auto-filled application form.
- Candidate information review and editing.
- Application submission.
- Application confirmation.

### Candidate application workflow

1. Candidate visits the public careers page.
2. Candidate views available published jobs.
3. Candidate selects a job.
4. Candidate clicks Apply Now.
5. Candidate uploads a PDF or DOCX resume.
6. Backend validates and temporarily processes the uploaded file.
7. Python extracts available candidate information.
8. Extracted information is returned to the frontend.
9. Application form fields are automatically populated.
10. Candidate reviews and corrects the information.
11. Candidate confirms the details and submits the application.
12. Backend saves the candidate profile and job application.
13. Candidate receives an application confirmation.

### Candidate application form

The form should support the following fields:

| Section | Fields |
|---|---|
| Personal Information | Full name, email, phone |
| Professional Information | Skills, total experience |
| Education | Degree, institution, graduation year |
| Work Experience | Company, designation, employment dates |
| Projects | Project name and description |
| Resume | Original uploaded resume |

The application should clearly distinguish automatically extracted information from missing or uncertain information.

**Important:** The resume upload must not automatically submit an application. Candidate confirmation is mandatory.

---

## 2.2 Recruiter Portal – Private Dashboard

**Purpose:** Allow recruiters to manage the complete recruitment process.

Recruiters must authenticate before accessing the private dashboard.

### Main features

- Recruiter signup.
- Recruiter login.
- Logout.
- Protected dashboard.
- Job creation and management.
- Job publishing and closing.
- Manual resume uploads.
- Individual and bulk resume uploads.
- Candidate management.
- Resume information extraction.
- Candidate profile correction.
- Evaluation criteria configuration.
- Candidate evaluation.
- Candidate shortlisting.
- Application status management.
- Recruiter notes and activity history.
- Recruitment analytics.

### Recruiter workflow

1. Recruiter creates an account.
2. Recruiter logs in.
3. Recruiter accesses the dashboard.
4. Recruiter creates a job.
5. Recruiter configures evaluation criteria.
6. Recruiter publishes the job.
7. Candidates can now view it on the public careers page.
8. Candidates apply through the public portal, or recruiters upload resumes manually.
9. Backend processes both types of resumes using the same extraction pipeline.
10. Recruiter reviews candidate profiles.
11. Evaluation engine evaluates candidates against job criteria.
12. Recruiter reviews shortlisted, needs-review, and unmatched candidates.
13. Recruiter updates application stages and manages recruitment.

---

## 2.3 Shared Backend Architecture

Both portals communicate with the same FastAPI backend.

| Module | Responsibility |
|---|---|
| Authentication | Recruiter signup, login, logout and session management |
| Jobs | Job creation, management and public job listings |
| Candidates | Centralized candidate profiles |
| Applications | Candidate-to-job application management |
| Resume Upload | File validation and storage |
| Extraction | Resume text and information extraction |
| Evaluation | Rule-based candidate evaluation |
| Shortlisting | Evaluation results and candidate categories |
| Storage | Local and cloud file storage abstraction |
| Audit | Important recruiter activities |

The backend must identify the source of every application:

- `candidate_portal`
- `recruiter_upload`

Both sources should create compatible candidate and application records.

---

# 3. User Roles and Permissions

## 3.1 User Types

| User | Access |
|---|---|
| Candidate | Public careers page and application submission |
| Recruiter | Private recruiter dashboard |
| Admin | Platform and recruiter administration, if enabled |

## 3.2 Authentication Requirements

Recruiter authentication and candidate application access must remain separate.

### Recruiter authentication

- Recruiters must sign up before accessing the dashboard.
- Recruiters must log in using registered credentials.
- Passwords must be securely hashed.
- Recruiter routes and APIs must be protected.
- Recruiters must be able to log out.
- Authentication must be validated by the backend, not just the frontend.

### Candidate access

- Candidates do not need recruiter accounts.
- Candidates can browse published jobs without signing in.
- Candidates can submit applications through public APIs.
- Candidates cannot access recruiter dashboard endpoints.
- Candidates cannot view other candidates' applications or resumes.

### Authorization

Authentication determines who the user is.

Authorization determines what the authenticated user is allowed to access.

The backend must enforce authorization for jobs, candidate records, applications, resumes, and administrative operations.

---

# 4. Functional Requirements

## 4.1 Recruiter Authentication

| ID | Requirement | Priority |
|---|---|---|
| FR-AUTH-01 | Recruiters must be able to create accounts. | Must |
| FR-AUTH-02 | Recruiters must be able to log in. | Must |
| FR-AUTH-03 | Recruiters must be able to log out. | Must |
| FR-AUTH-04 | Passwords must be securely hashed. | Must |
| FR-AUTH-05 | Protected recruiter routes must require authentication. | Must |
| FR-AUTH-06 | Backend APIs must validate authentication tokens or sessions. | Must |
| FR-AUTH-07 | The system should support password reset. | Should |
| FR-AUTH-08 | The system should support role-based authorization. | Should |

### Signup fields

- Full name
- Email address
- Password
- Confirm password

### Login fields

- Email address
- Password

Email uniqueness and password validation must be enforced by the backend.

Recruiter account approval, email verification, and organization assignment should be finalized before enabling unrestricted public recruiter registration.

---

## 4.2 Public Careers Page

| ID | Requirement | Priority |
|---|---|---|
| FR-PUBLIC-01 | Candidates must be able to view published jobs. | Must |
| FR-PUBLIC-02 | Candidates must be able to view job descriptions. | Must |
| FR-PUBLIC-03 | Candidates must be able to search jobs. | Should |
| FR-PUBLIC-04 | Candidates must be able to filter available jobs. | Should |
| FR-PUBLIC-05 | Candidates must be able to open individual job details. | Must |
| FR-PUBLIC-06 | Candidates must be able to apply without recruiter login. | Must |
| FR-PUBLIC-07 | Only published and open jobs must accept applications. | Must |
| FR-PUBLIC-08 | The system must display an application confirmation after successful submission. | Must |

---

## 4.3 Job Management

| ID | Requirement | Priority |
|---|---|---|
| FR-JOB-01 | Recruiters must be able to create jobs. | Must |
| FR-JOB-02 | Recruiters must be able to edit jobs. | Must |
| FR-JOB-03 | Recruiters must be able to view job details. | Must |
| FR-JOB-04 | Recruiters must be able to publish jobs. | Must |
| FR-JOB-05 | Recruiters must be able to close jobs. | Must |
| FR-JOB-06 | Recruiters must be able to archive jobs. | Must |
| FR-JOB-07 | Jobs must contain title, description, status, and owner. | Must |
| FR-JOB-08 | Jobs should support department, location, employment type, and experience range. | Should |
| FR-JOB-09 | Jobs must support recruiter-defined evaluation criteria. | Must |

### Job statuses

- `draft`
- `published`
- `closed`
- `archived`

Only published jobs should appear on the public careers page.

---

## 4.4 Resume Upload and Storage

The system must support two resume-upload sources.

### A. Candidate portal uploads

Candidates upload resumes while applying for a specific job.

The system must:
- Validate the uploaded file.
- Extract candidate information.
- Return extracted data for application form auto-fill.
- Retain the resume for the application workflow.
- Save the application only after candidate confirmation.

### B. Recruiter portal uploads

Recruiters upload resumes from the private dashboard.

The system must:
- Support individual resume uploads.
- Support multiple resume uploads.
- Allow recruiters to associate resumes with a selected job.
- Process resumes automatically.
- Create or update candidate profiles.
- Create corresponding application records.
- Display processing status.

### Supported formats

- PDF (`.pdf`)
- DOCX (`.docx`)

### File validation

The backend must validate:

- File extension.
- MIME type.
- File size.
- File integrity.
- Allowed file formats.

Invalid files must be rejected with understandable error messages.

---

# 5. Resume Auto-Fill and Information Extraction

This is one of the main features of the candidate application workflow.

## 5.1 Objective

Reduce manual data entry by extracting relevant information from uploaded resumes and automatically populating the candidate application form.

The system will use conventional Python document-processing libraries and deterministic extraction rules.

## 5.2 Resume Processing Workflow

**Step 1 – Upload resume**

Candidate uploads a resume.

Example: `Rohit_Resume.pdf`

**Step 2 – Extract document text**

Use:

- PyMuPDF for PDF files.
- python-docx for DOCX files.

**Step 3 – Extract candidate information**

The backend attempts to identify:

| Information | Extraction method |
|---|---|
| Full name | Header and section-based rules |
| Email | Regular expressions |
| Phone | Pattern matching and validation |
| Skills | Skills dictionary and aliases |
| Education | Section and keyword-based parsing |
| Work experience | Employment section and date parsing |
| Projects | Project section extraction |
| Total experience | Employment date calculation |

**Step 4 – Return structured information**

The extracted information is validated using Pydantic schemas and returned to the frontend.

**Step 5 – Auto-fill application form**

The frontend populates the corresponding form fields.

**Step 6 – Candidate reviews information**

Candidates can:
- Edit their full name.
- Correct their email or phone number.
- Add missing skills.
- Edit education details.
- Correct employment information.
- Add or edit projects.

**Step 7 – Confirm and submit**

Only after confirmation will the backend create the final application record.

## 5.3 Example Auto-Filled Form

| Field | Extracted information |
|---|---|
| Full Name | Rohit Ganji |
| Email | rohit@example.com |
| Phone | 9876543210 |
| Skills | Python, React, FastAPI, PostgreSQL |
| Education | B.Tech – Computer Science |
| Experience | 1 year |
| Projects | WorkSphere |

*Example data only.*

## 5.4 Important Extraction Rules

- Missing information must remain empty.
- The system must not invent candidate details.
- Uncertain fields must be identified for review.
- Candidates must be able to edit extracted information.
- Original resume files must be retained separately from structured candidate data.
- Candidate corrections must be saved as the confirmed application information.
- Parsing errors must not silently create complete applications.

**Parsing limitation:** Traditional parsing cannot guarantee perfect extraction from every resume layout. Scanned PDFs and complex formatting may require additional OCR support in a later release.

---

# 6. Resume Storage Strategy

The system will use a storage abstraction so that changing from local storage to cloud storage does not require rewriting the resume-processing or application business logic.

## 6.1 Phase 1 – Local Development

Store uploaded resumes in the backend.

Example structure:

```text
backend/
├── app/
├── uploads/
│   └── resumes/
│       ├── resume_001.pdf
│       ├── resume_002.docx
│       └── resume_003.pdf
├── requirements.txt
└── main.py
```

PostgreSQL stores resume metadata and file paths.

Example metadata:

- Resume ID
- Candidate ID, when available
- Original filename
- Stored filename
- File type
- File size
- Storage path
- Upload source
- Processing status
- Uploaded timestamp

Example database path:

```text
uploads/resumes/resume_001.pdf
```

### Local storage security

- Keep uploaded files outside publicly accessible static directories.
- Validate file types and sizes.
- Generate unique stored filenames.
- Prevent path traversal.
- Do not expose local storage paths to public users.
- Access files through authorized backend endpoints.
- Never execute uploaded files.

## 6.2 Phase 2 – Cloud Deployment

Move resume files to object storage.

Supported options:

- Cloudflare R2.
- AWS S3.

PostgreSQL will be moved to a managed cloud database.

The application should use a common storage interface.

Example:

```python
class StorageService:
    def save_file(self, file):
        pass

    def get_file(self, file_key):
        pass

    def delete_file(self, file_key):
        pass
```

Implement separate storage providers:

```text
storage/
├── base.py
├── local_storage.py
└── cloud_storage.py
```

The storage provider should be selected through environment configuration.

The resume-processing service should not need to know whether a file is stored locally or in cloud storage.

---

# 7. Candidate and Application Management

## 7.1 Candidate Profile

A candidate represents a person in the recruitment system.

Candidate information includes:

- Full name.
- Email.
- Phone.
- Location.
- Skills.
- Education.
- Employment history.
- Projects.
- Resume references.

## 7.2 Application Record

An application represents a candidate applying for a particular job.

A candidate can apply to multiple jobs.

Each application must store:

- Candidate ID.
- Job ID.
- Resume ID.
- Application source.
- Application status.
- Submission timestamp.
- Confirmed application information.

### Application source

```text
candidate_portal
recruiter_upload
```

### Application statuses

- `application_received`
- `under_review`
- `shortlisted`
- `interview`
- `selected`
- `rejected`
- `withdrawn`

The evaluation category and recruiter workflow status must be maintained separately.

For example, a candidate can meet all configured criteria but remain in `application_received` until a recruiter reviews the application.

---

# 8. Rule-Based Evaluation Engine

The initial release will use deterministic evaluation rather than AI-based ranking.

## 8.1 Supported Criteria

- Minimum experience.
- Mandatory skills.
- Preferred skills.
- Education requirements.
- Location, when enabled.
- Other supported structured criteria.

## 8.2 Evaluation Workflow

1. Candidate application is created.
2. Resume information is extracted and confirmed.
3. The candidate profile is associated with the job.
4. Backend retrieves the active evaluation rules.
5. Evaluation engine compares candidate information against configured criteria.
6. System calculates the configured score.
7. System assigns an evaluation category.
8. Recruiter sees the evaluation explanation.

## 8.3 Evaluation Categories

**Shortlisted / Meets Criteria**
- Mandatory requirements are confirmed as met.
- Configured score threshold is satisfied, if enabled.

**Needs Review**
- Required information is missing or uncertain.
- Recruiter verification is required.

**Not Matched**
- Available information confirms that at least one mandatory requirement is not met.

## 8.4 Explainability

Each result must show:
- Criteria evaluated.
- Criteria matched.
- Criteria not matched.
- Missing information.
- Preferred skills score.
- Reason for the final evaluation category.

Recruiters must be able to override system recommendations with a recorded reason.

The system must never make autonomous hiring or rejection decisions.

---

# 9. Recruiter Dashboard

## 9.1 Dashboard Overview

Display:

- Total active jobs.
- Total applications.
- Applications received through the candidate portal.
- Resumes uploaded manually.
- Applications awaiting processing.
- Shortlisted candidates.
- Candidates requiring review.
- Candidates not matching criteria.
- Recent recruiter activities.

## 9.2 Jobs Page

Display:

- Job title.
- Department.
- Location.
- Job status.
- Total applications.
- Shortlisted candidates.
- Last updated date.
- Actions to view, edit, publish, close, and archive.

## 9.3 Candidate Management

Recruiters must be able to:

- View candidates.
- Search candidates.
- Filter candidates.
- Sort candidate lists.
- View candidate profiles.
- Download original resumes through secure access.
- Correct extracted information.
- Add recruiter notes.
- Update application stages.
- Review evaluation explanations.

## 9.4 Job Candidate Workspace

Recommended tabs:

- Overview.
- Applications.
- Evaluation Rules.
- Analytics.
- Activity.

---

# 10. Proposed Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React | Candidate and recruiter interfaces |
| Language | TypeScript | Frontend type safety |
| Styling | Tailwind CSS | UI styling |
| Client state | Zustand | Local UI state |
| Server state | TanStack Query | API data fetching and caching |
| Backend | Python + FastAPI | REST APIs and business logic |
| Validation | Pydantic | Request and extraction validation |
| PDF parsing | PyMuPDF | PDF text extraction |
| DOCX parsing | python-docx | DOCX text extraction |
| Pattern matching | Python `re` | Email and phone extraction |
| Database | PostgreSQL | Persistent structured data |
| ORM | SQLAlchemy | Database access |
| Migrations | Alembic | Database schema migrations |
| Authentication | JWT or secure session-based authentication | Recruiter authentication |
| Password security | Argon2 or bcrypt | Password hashing |
| Background jobs | Celery or ARQ | Resume processing and bulk evaluation |
| Queue/cache | Redis | Background task management |
| Local storage | Backend local folder | Development resume storage |
| Cloud storage | Cloudflare R2 / AWS S3 | Production resume storage |
| Testing | Pytest, HTTPX | Backend testing |
| Frontend testing | Vitest / React Testing Library | Frontend testing |
| Deployment | Docker | Consistent environments |

---

# 11. High-Level System Architecture

```text
                  CANDIDATE
                      |
                      v
             PUBLIC CAREERS PORTAL
                      |
              Browse Jobs / Apply
                      |
                      |
                      v
                  FASTAPI
                      ^
                      |
              HTTPS REST APIs
                      |
                      |
                RECRUITER
                      |
                      v
              RECRUITER PORTAL
              Signup / Login
              Dashboard / Jobs
              Resume Upload
              Candidates / Rules
                      |
                      |
                      v
             SHARED BACKEND SERVICES
        ----------------------------------
        Authentication
        Authorization
        Job Management
        Candidate Management
        Applications
        Resume Upload
        Resume Extraction
        Rule-Based Evaluation
        Shortlisting
        Audit Logging
        ----------------------------------
                 |          |
                 v          v
             PostgreSQL   File Storage
                          Local / Cloud
                 |
                 v
          Background Worker
                 |
          Resume Processing
          Information Extraction
          Candidate Evaluation
```

## 11.1 Architecture Recommendation

Start with a modular monolith rather than microservices.

Maintain separate frontend applications or clearly separated frontend entry points for candidate and recruiter experiences.

Both should communicate with the same backend API.

Keep backend business logic organized into independent modules.

---

# 12. Proposed Backend Structure

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── database.py
│   │   └── logging.py
│   │
│   ├── modules/
│   │   ├── auth/
│   │   ├── users/
│   │   ├── organizations/
│   │   ├── jobs/
│   │   ├── candidates/
│   │   ├── applications/
│   │   ├── resumes/
│   │   ├── extraction/
│   │   ├── evaluation/
│   │   ├── analytics/
│   │   └── audit/
│   │
│   ├── storage/
│   │   ├── base.py
│   │   ├── local_storage.py
│   │   └── cloud_storage.py
│   │
│   ├── workers/
│   │   ├── resume_tasks.py
│   │   └── evaluation_tasks.py
│   │
│   └── shared/
│       ├── exceptions.py
│       ├── permissions.py
│       └── schemas.py
│
├── uploads/
│   └── resumes/
│
├── alembic/
├── tests/
├── requirements.txt
└── Dockerfile
```

Each module should separate routes, schemas, models, services, and database operations.

---

# 13. Database Design

## 13.1 Main Tables

| Table | Purpose |
|---|---|
| organizations | Organization information |
| users | Recruiter accounts |
| roles | User roles |
| permissions | Access-control definitions |
| jobs | Job openings |
| candidates | Centralized candidate profiles |
| applications | Candidate-to-job relationships |
| resumes | Original resume metadata and file references |
| resume_extractions | Extracted resume information |
| candidate_skills | Candidate skills |
| candidate_experiences | Employment records |
| candidate_education | Education records |
| candidate_projects | Project information |
| evaluation_rule_versions | Versioned job criteria |
| evaluation_results | Candidate evaluation results |
| evaluation_details | Criterion-level results |
| recruiter_notes | Recruiter comments |
| candidate_activities | Application activity history |
| audit_logs | Important system actions |

## 13.2 Important Relationships

```text
Organizations
    |
    ├── Users
    |
    └── Jobs
          |
          ├── Evaluation Rule Versions
          |
          └── Applications
                  |
                  └── Candidates
                         |
                         ├── Resumes
                         ├── Skills
                         ├── Education
                         ├── Experience
                         └── Projects

Applications
    ├── Evaluation Results
    ├── Recruiter Notes
    └── Candidate Activities
```

## 13.3 Important Database Rules

1. A candidate must be separate from an application.
2. A candidate may have multiple applications.
3. Each application must reference a specific job.
4. Resume files must be stored separately from structured candidate information.
5. Every resume must have a storage key or file path.
6. Application source must be recorded.
7. Evaluation results must reference the relevant rule version.
8. Candidate information must not be duplicated unnecessarily.
9. Unique constraints must prevent duplicate recruiter accounts.
10. Foreign keys and indexes must preserve data integrity.

---

# 14. Proposed REST API Endpoints

All endpoints should be versioned under `/api/v1`.

## 14.1 Recruiter Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Recruiter signup |
| POST | `/auth/login` | Recruiter login |
| POST | `/auth/logout` | Recruiter logout |
| POST | `/auth/refresh` | Refresh authentication |
| GET | `/auth/me` | Get authenticated recruiter |

## 14.2 Public Careers APIs

These endpoints do not require recruiter authentication.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/public/jobs` | List published jobs |
| GET | `/public/jobs/{job_id}` | Get job details |
| POST | `/public/resumes/parse` | Upload and extract resume information |
| POST | `/public/jobs/{job_id}/applications` | Submit confirmed application |

The resume parsing endpoint should return extracted information without creating a final application.

The application submission endpoint must validate the candidate's confirmed information before saving the application.

## 14.3 Recruiter Job APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/jobs` | Create job |
| GET | `/jobs` | List recruiter jobs |
| GET | `/jobs/{job_id}` | Get job details |
| PATCH | `/jobs/{job_id}` | Update job |
| POST | `/jobs/{job_id}/publish` | Publish job |
| POST | `/jobs/{job_id}/close` | Close job |
| POST | `/jobs/{job_id}/archive` | Archive job |

## 14.4 Recruiter Resume APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/jobs/{job_id}/resumes` | Upload individual or multiple resumes |
| GET | `/resumes/{resume_id}` | Get resume metadata |
| GET | `/resumes/{resume_id}/download` | Secure resume download |
| POST | `/resumes/{resume_id}/reprocess` | Retry extraction |

## 14.5 Candidate and Application APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/candidates` | List candidates |
| GET | `/candidates/{candidate_id}` | Candidate profile |
| PATCH | `/candidates/{candidate_id}` | Update candidate information |
| GET | `/applications` | List applications |
| GET | `/applications/{application_id}` | Application details |
| PATCH | `/applications/{application_id}` | Update application status |

## 14.6 Evaluation APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/jobs/{job_id}/rules` | Get evaluation rules |
| PUT | `/jobs/{job_id}/rules` | Save evaluation rules |
| GET | `/jobs/{job_id}/rules/versions` | Get rule history |
| POST | `/jobs/{job_id}/evaluations/run` | Start evaluation |
| GET | `/jobs/{job_id}/evaluations` | Get evaluation results |
| POST | `/applications/{application_id}/evaluations/override` | Record recruiter override |

## 14.7 Dashboard APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/dashboard/summary` | Recruiter dashboard statistics |
| GET | `/jobs/{job_id}/analytics` | Job analytics |

---

# 15. Security and Privacy Requirements

Candidate resumes contain personal information and must be handled securely.

### Authentication

- Hash passwords securely.
- Protect recruiter APIs.
- Validate authentication tokens or sessions.
- Apply authorization checks on protected resources.
- Keep authentication secrets in environment variables.

### Resume security

- Store resumes privately.
- Validate file type, MIME type, and size.
- Generate unique filenames.
- Prevent unauthorized file access.
- Do not expose local file paths.
- Use authorized download endpoints or short-lived signed URLs in cloud deployment.

### Candidate data protection

- Candidates must only submit applications for valid, open jobs.
- Candidates must not access other candidates' data.
- Recruiters must only access records permitted by their role and organization.
- Avoid storing unnecessary personal information.
- Define data retention and deletion policies.
- Avoid logging passwords, tokens, and full resume content.

### Public API protection

- Apply upload limits.
- Apply request validation.
- Implement rate limiting for public upload and application endpoints.
- Prevent duplicate submissions according to defined application rules.
- Do not trust candidate IDs, job ownership, or application status supplied by the frontend without backend validation.

---

# 16. Non-Functional Requirements

## Performance
- Use pagination for candidate and job lists.
- Process larger resumes asynchronously where appropriate.
- Avoid blocking API requests during bulk processing.
- Optimize database queries.

## Reliability
- Failed resume extraction must not crash the application.
- Resume processing must maintain individual file statuses.
- Retried tasks must not create duplicate applications.
- Use database transactions for related records.

## Usability
- Provide clear validation messages.
- Display resume extraction progress.
- Make auto-filled fields editable.
- Identify missing or uncertain information.
- Provide responsive layouts for both portals.

## Maintainability
- Use modular backend architecture.
- Maintain database migrations.
- Write unit and integration tests.
- Document API contracts.
- Keep storage providers interchangeable.

---

# 17. Development Roadmap

The development roadmap is divided into implementation phases.

## Phase 1 – Recruiter Authentication and Foundation

**Primary objective: Build recruiter signup and login functionality.**

Tasks:

- Initialize React and TypeScript frontend.
- Initialize FastAPI backend.
- Configure PostgreSQL.
- Configure environment variables.
- Configure SQLAlchemy and Alembic.
- Design the initial users table.
- Implement recruiter signup.
- Implement recruiter login.
- Implement password hashing.
- Implement JWT or secure session authentication.
- Implement logout.
- Create protected recruiter routes.
- Create recruiter signup page.
- Create recruiter login page.
- Create a basic protected recruiter dashboard.
- Test authentication and authorization.

**Deliverable:** A working recruiter authentication system with signup, login, logout, and protected dashboard access.

## Phase 2 – Job Management and Public Careers Page

Tasks:

- Implement job database models.
- Build recruiter job management screens.
- Implement job CRUD APIs.
- Implement job publishing and closing.
- Build public careers page.
- Display published jobs.
- Build job details page.
- Connect public job APIs.

**Deliverable:** Recruiters can publish jobs, and candidates can view them publicly.

## Phase 3 – Resume Upload and Local Storage

Tasks:

- Create local resume storage directory.
- Implement file validation.
- Implement PDF and DOCX uploads.
- Store files in the backend uploads directory.
- Save resume metadata in PostgreSQL.
- Implement secure resume retrieval.
- Implement recruiter individual and bulk upload interfaces.

**Deliverable:** Candidates and recruiters can upload valid resumes using their respective portals.

## Phase 4 – Resume Extraction and Candidate Auto-Fill

Tasks:

- Implement PyMuPDF extraction.
- Implement python-docx extraction.
- Implement email extraction.
- Implement phone extraction.
- Implement skills dictionary.
- Implement education extraction.
- Implement employment and project extraction.
- Create structured Pydantic response schemas.
- Build candidate auto-fill form.
- Implement editable extracted fields.
- Implement candidate confirmation and submission.
- Save candidate and application records.

**Deliverable:** Candidates can upload resumes, review auto-filled information, correct it, and submit applications.

## Phase 5 – Recruiter Candidate Management

Tasks:

- Implement centralized candidate profiles.
- Link candidates to applications.
- Process recruiter-uploaded resumes.
- Implement candidate lists.
- Implement candidate profile pages.
- Implement search and filters.
- Implement application source tracking.
- Add recruiter notes and status management.

**Deliverable:** Recruiters can manage candidates from both application sources.

## Phase 6 – Rule-Based Evaluation Engine

Tasks:

- Design evaluation rule schemas.
- Implement mandatory criteria.
- Implement preferred criteria.
- Implement experience evaluation.
- Implement skill normalization.
- Implement weighted scoring.
- Implement evaluation categories.
- Add criterion-level explanations.
- Implement rule versioning.
- Add recruiter override functionality.

**Deliverable:** Recruiters can evaluate and shortlist candidates using transparent, configurable rules.

## Phase 7 – Dashboard, Analytics and Background Processing

Tasks:

- Implement recruiter dashboard statistics.
- Implement job-level analytics.
- Add background resume processing.
- Add bulk evaluation.
- Add processing status tracking.
- Add audit logs.
- Add evaluation history.
- Improve search and filtering.

**Deliverable:** A complete operational recruiter dashboard.

## Phase 8 – Cloud Deployment

Tasks:

- Configure managed PostgreSQL.
- Implement Cloudflare R2 or AWS S3 storage.
- Replace local storage provider through configuration.
- Configure Docker.
- Configure production environment variables.
- Implement backups.
- Configure monitoring and logging.
- Complete security testing.
- Deploy candidate and recruiter portals.

**Deliverable:** A cloud-deployed ATS with private resume storage and production-ready infrastructure.

---

# 18. Testing and Acceptance Criteria

## Authentication Testing

- Recruiter can register successfully.
- Duplicate email registration is rejected.
- Invalid login credentials are rejected.
- Passwords are never stored in plain text.
- Unauthenticated users cannot access recruiter dashboard APIs.
- Logout invalidates the session or refresh token as designed.

## Candidate Portal Testing

- Candidates can view published jobs.
- Candidates cannot apply for closed or archived jobs.
- Candidates can upload valid PDF and DOCX files.
- Extracted information populates the correct form fields.
- Candidates can edit extracted information.
- Missing fields remain editable.
- Application is not saved before confirmation.
- Successful submission creates the correct application record.

## Recruiter Portal Testing

- Recruiters can create and publish jobs.
- Recruiters can upload resumes.
- Resumes are processed correctly.
- Candidate profiles are created or updated.
- Applications are linked to the correct jobs.
- Recruiters can view and correct candidate information.

## Evaluation Testing

- Mandatory criteria are evaluated correctly.
- Preferred criteria contribute to the configured score.
- Missing information is marked for review.
- Evaluation results are repeatable.
- Rule changes create new versions.
- Existing candidates can be re-evaluated.

## Storage Testing

- Files are stored in the local backend directory during development.
- File metadata is saved in PostgreSQL.
- Unauthorized users cannot access resumes.
- Invalid files are rejected.
- The storage interface supports switching to cloud storage without changing core application services.

---

# 19. Assumptions and Open Decisions

| Topic | Initial Decision |
|---|---|
| Product architecture | Two portals, one shared backend |
| Candidate authentication | Not required for initial application workflow |
| Recruiter authentication | Signup and login required |
| Recruiter registration | Signup page; account approval policy to be finalized |
| Frontend | React + TypeScript |
| Backend | Python + FastAPI |
| Database | PostgreSQL |
| Resume formats | PDF and DOCX |
| Resume parsing | PyMuPDF and python-docx |
| Information extraction | Deterministic parsing and patterns |
| Candidate auto-fill | Included |
| Candidate confirmation | Mandatory before application submission |
| Recruiter resume uploads | Individual and bulk |
| Application source tracking | Required |
| Initial file storage | Local backend directory |
| Production file storage | Cloudflare R2 or AWS S3 |
| Production database | Managed PostgreSQL |
| Evaluation engine | Rule-based |
| AI/ML | Excluded from initial release |
| Multi-tenancy | Architecture should support future organization isolation |
| Background processing | Added when processing requirements justify it |

---

# 20. Future Enhancements

Potential future capabilities:

- Candidate account creation and application tracking.
- Candidate application status tracking.
- Email confirmations and notifications.
- Interview scheduling.
- Interview feedback management.
- Recruiter assignments.
- Advanced candidate search.
- Candidate comparison.
- Resume OCR for scanned documents.
- Multi-tenant SaaS architecture.
- Organization-level role management.
- External job-board integrations.
- Optional AI-assisted extraction and semantic search in a separately evaluated future release.

---

# 21. Final Product Workflow

The final application will support two entry points into one recruitment workflow.

### Workflow A – Candidate applies

1. Candidate visits the public careers page.
2. Candidate views available jobs.
3. Candidate selects a job.
4. Candidate uploads a resume.
5. Backend extracts candidate information.
6. Frontend automatically populates the application form.
7. Candidate reviews and corrects information.
8. Candidate confirms and submits.
9. Backend saves the candidate and application.
10. Recruiter sees the new application in the private dashboard.
11. Evaluation engine evaluates the candidate against job requirements.
12. Recruiter reviews and manages the application.

### Workflow B – Recruiter uploads manually

1. Recruiter signs in.
2. Recruiter opens the dashboard.
3. Recruiter selects a job.
4. Recruiter uploads one or more resumes.
5. Backend validates and stores the files.
6. Resume information is extracted.
7. Candidate profiles and applications are created or updated.
8. Recruiter reviews extracted information.
9. Evaluation engine evaluates candidates.
10. Recruiter reviews shortlisted candidates and manages recruitment.

---

# 22. Final Product Definition

Recruiter Workspace is a dual-portal, rule-based Applicant Tracking System built using React, TypeScript, Python, FastAPI, and PostgreSQL.

Its core architecture consists of:

- **Candidate Portal:** Public job discovery, resume upload, resume auto-fill, information correction, and application submission.
- **Recruiter Portal:** Signup, login, job management, manual resume uploads, candidate management, evaluation, and shortlisting.
- **Shared Backend:** Authentication, authorization, job management, candidate management, applications, resume extraction, evaluation, and storage.
- **Database:** Centralized candidate, recruiter, job, application, and evaluation records.
- **File Storage:** Local storage during development and private cloud object storage during deployment.

**Initial implementation boundary:** No AI, no machine learning, and no LLM dependency. Resume processing and candidate evaluation will use conventional Python document parsing, structured data, and deterministic business rules.

**First development milestone:** Build the recruiter signup and login system, establish the PostgreSQL connection, and protect the recruiter dashboard before implementing the remaining recruitment modules.
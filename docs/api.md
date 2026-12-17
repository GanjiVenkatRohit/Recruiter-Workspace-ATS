# API Reference (`/api/v1`)

All REST endpoints are versioned under `/api/v1` (plus `GET /health`). Recruiter endpoints require valid HTTP-only session cookies (`ats_access_token` / `ats_refresh_token`) and are strictly scoped to `current_user.organization_id`.

## Authentication
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Public (rate-limited) | Register recruiter + workspace, issue HTTP-only cookies |
| `POST` | `/api/v1/auth/signup` | Public (rate-limited) | Alias for `/register` |
| `POST` | `/api/v1/auth/login` | Public (rate-limited) | Authenticate recruiter, issue HTTP-only cookies |
| `POST` | `/api/v1/auth/refresh` | Refresh cookie | Rotate refresh session and issue new access cookie |
| `POST` | `/api/v1/auth/logout` | Session | Revoke refresh session and clear cookies |
| `GET` | `/api/v1/auth/me` | Recruiter | Get current authenticated recruiter |

## Public Careers & Candidate Applications
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/public/jobs` | Public | List `published` jobs (supports `search`, `department`, `location`, `employment_type`, `page`, `page_size`) |
| `GET` | `/api/v1/public/jobs/{job_id}` | Public | Get details for a `published` job |
| `POST` | `/api/v1/public/resumes/parse` | Public (rate-limited) | Validate, privately store, and extract resume fields (`candidate_portal`) |
| `POST` | `/api/v1/public/jobs/{job_id}/applications` | Public (rate-limited) | Submit reviewed & confirmed (`confirmed: true`) application |

## Recruiter Job Management
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/jobs` | Recruiter | Create draft or immediately published job |
| `GET` | `/api/v1/jobs` | Recruiter | List organization jobs with `status` & `search` filters |
| `GET` | `/api/v1/jobs/{job_id}` | Recruiter | Get job details |
| `PATCH` | `/api/v1/jobs/{job_id}` | Recruiter | Update non-archived job |
| `POST` | `/api/v1/jobs/{job_id}/publish` | Recruiter | Publish draft/closed job |
| `POST` | `/api/v1/jobs/{job_id}/close` | Recruiter | Close job |
| `POST` | `/api/v1/jobs/{job_id}/archive` | Recruiter | Archive job |

## Recruiter Resumes, Candidates & Applications
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/resumes/parse` | Recruiter | Upload & extract single resume (`recruiter_upload`) |
| `GET` | `/api/v1/resumes/{resume_id}` | Recruiter | Get resume metadata (hides storage key) |
| `GET` | `/api/v1/resumes/{resume_id}/download` | Recruiter | Authorized binary file download |
| `POST` | `/api/v1/jobs/{job_id}/resumes` | Recruiter | Single/bulk multi-file upload with per-file status |
| `POST` | `/api/v1/applications/manual` | Recruiter | Save reviewed manual application |
| `GET` | `/api/v1/applications` | Recruiter | List applications (`job_id`, `source`, `status`, `search`) |
| `GET` | `/api/v1/applications/{application_id}` | Recruiter | Get application with notes, timeline, and evaluation |
| `PATCH` | `/api/v1/applications/{application_id}` | Recruiter | Update workflow stage (`status` alias supported) |
| `POST` | `/api/v1/applications/{application_id}/notes` | Recruiter | Add internal recruiter note |
| `GET` | `/api/v1/candidates` | Recruiter | List centralized candidates (`search`, `skill`, `sort_by`) |
| `GET` | `/api/v1/candidates/{candidate_id}` | Recruiter | Get candidate profile and linked applications |
| `PATCH` | `/api/v1/candidates/{candidate_id}` | Recruiter | Correct centralized candidate profile fields |

## Evaluation, Dashboard & Audit Logs
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/jobs/{job_id}/rules` | Recruiter | Get active evaluation rule version |
| `PUT` | `/api/v1/jobs/{job_id}/rules` | Recruiter | Save a new incremented evaluation rule version |
| `GET` | `/api/v1/jobs/{job_id}/rules/versions` | Recruiter | List rule version history |
| `POST` | `/api/v1/jobs/{job_id}/evaluations/run` | Recruiter | Evaluate all applications for a job |
| `GET` | `/api/v1/jobs/{job_id}/evaluations` | Recruiter | List latest evaluation results sorted by score |
| `POST` | `/api/v1/applications/{application_id}/evaluate` | Recruiter | Evaluate a single application |
| `POST` | `/api/v1/applications/{application_id}/evaluations/override` | Recruiter | Override recommendation with mandatory reason |
| `GET` | `/api/v1/dashboard/summary` | Recruiter | Workspace counts and latest 10 audit events |
| `GET` | `/api/v1/jobs/{job_id}/analytics` | Recruiter | Per-job source, stage, and evaluation breakdown |
| `GET` | `/api/v1/audit-logs` | Recruiter | Paginated organization audit logs |

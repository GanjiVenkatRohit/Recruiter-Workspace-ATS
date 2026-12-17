# Database Schema (`ats_db`)

Schema changes are versioned in `backend/alembic/versions/` (`0001` through `0006`).

## Implemented Tables

| Migration | Table | Purpose |
|---|---|---|
| `0001` | `organizations` | Tenant/workspace boundaries (`id`, `name`, `slug`) |
| `0001` | `users` | Recruiter accounts (`organization_id`, `full_name`, `email`, Argon2 `password_hash`, `role`) |
| `0001` | `refresh_sessions` | SHA-256 hashed revocable refresh token sessions |
| `0002` | `jobs` | Job openings (`status`: `draft`/`published`/`closed`/`archived`, experience range) |
| `0003` | `resumes` | Private resume file metadata (`storage_key`, `sha256_checksum`, `upload_source`, `processing_status`) |
| `0003` | `resume_extractions` | Extracted raw text, normalized JSON, `uncertain_fields`, `parser_version` |
| `0004` | `candidates` | Centralized org-scoped candidate profiles (`uq_candidates_org_email`) |
| `0004` | `applications` | Job-to-candidate applications (`uq_applications_job_candidate`, `source`, `status`, `confirmed_data`) |
| `0005` | `recruiter_notes` | Recruiter comments on applications |
| `0005` | `candidate_activities` | Application activity timeline |
| `0005` | `evaluation_rule_versions` | Versioned per-job rule configurations (`mandatory_skills`, `preferred_skills`, `min_experience_years`, `required_education_keywords`, `preferred_locations`, `shortlist_score_threshold`) |
| `0005` | `evaluation_results` | Stored overall/preferred scores, category, summary, and override metadata |
| `0005` | `evaluation_details` | Criterion-level status (`matched`/`not_matched`/`missing_info`) and explanations |
| `0006` | `audit_logs` | Immutable organization audit trail |

# Recruiter Workspace — Rule-Based ATS

Dual-portal, rule-based Applicant Tracking System built with **React + JavaScript** (`candidate-portal` and `recruiter-portal`), **FastAPI**, and **PostgreSQL**.

## Monorepo Layout

- `backend/` — Shared FastAPI API (`app/modules/`, `app/core/`, `app/shared/`, `alembic/`, `tests/`)
- `frontend/candidate-portal/` — Public careers & application portal (`http://localhost:5173`)
- `frontend/recruiter-portal/` — Private recruiter workspace (`http://localhost:5174`)

## Local Development Setup (Phase 1)

### 1. Configure Backend Environment
Edit `backend/.env` and replace `YOUR_POSTGRES_PASSWORD` in `DATABASE_URL` with your local PostgreSQL password for `ats_db`.

### 2. Run Database Migrations
```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

### 3. Run the FastAPI Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 4. Run the Frontend Portals
Recruiter Portal (`http://localhost:5174`):
```powershell
cd frontend\recruiter-portal
npm run dev
```

Candidate Portal (`http://localhost:5173`):
```powershell
cd frontend\candidate-portal
npm run dev
```

### 5. Run Backend Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests -v
```

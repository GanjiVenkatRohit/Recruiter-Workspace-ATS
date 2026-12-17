# Local & Deployment Guide

## Local Development (Without Docker)

1. **PostgreSQL 18 (`ats_db`):**
   Ensure PostgreSQL is running on `127.0.0.1:5432` and `backend/.env` has your `DATABASE_URL`.
2. **Apply Database Migrations:**
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m alembic upgrade head
   ```
3. **Start FastAPI Backend (`http://127.0.0.1:8000`):**
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
   ```
4. **Start Candidate Portal (`http://localhost:5173`):**
   ```powershell
   cd frontend\candidate-portal
   npm run dev
   ```
5. **Start Recruiter Portal (`http://localhost:5174`):**
   ```powershell
   cd frontend\recruiter-portal
   npm run dev
   ```

## Production Checklist
- Set `APP_ENV=production`, `DEBUG=false`, `COOKIE_SECURE=true`, and a strong random `SECRET_KEY`.
- Set `CANDIDATE_PORTAL_ORIGIN` and `RECRUITER_PORTAL_ORIGIN` to HTTPS origins and configure a reverse proxy forwarding `/api` to FastAPI so HTTP-only cookies work seamlessly.
- Run `alembic upgrade head` against managed PostgreSQL during deployment.
- Keep `backend/uploads/resumes/` outside public web roots (or configure cloud object storage when ready).

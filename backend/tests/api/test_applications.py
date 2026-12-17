from io import BytesIO

import fitz
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.candidates.models import Candidate


def _make_pdf(lines: list[str]) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 16
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _setup_recruiter_and_jobs(client: TestClient, email: str, org_name: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Recruiter One",
            "email": email,
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "organization_name": org_name,
        },
    )
    assert reg.status_code == 201

    job1 = client.post(
        "/api/v1/jobs",
        json={
            "title": "Backend Engineer",
            "description": "Develop FastAPI backend services and PostgreSQL schemas.",
            "publish_immediately": True,
        },
    ).json()["id"]

    job2 = client.post(
        "/api/v1/jobs",
        json={
            "title": "Frontend Engineer",
            "description": "Build React + Tailwind user interfaces.",
            "publish_immediately": True,
        },
    ).json()["id"]

    return job1, job2


def test_public_application_confirmation_deduplication_and_multi_job(
    client: TestClient,
    db_session: Session,
) -> None:
    job1_id, job2_id = _setup_recruiter_and_jobs(client, "alice@acme.com", "Acme Org")
    client.cookies.clear()

    pdf = _make_pdf(
        [
            "Riya Verma",
            "riya.verma@example.com | 9876543210",
            "Skills",
            "Python, FastAPI, PostgreSQL",
        ]
    )
    parse_resp = client.post(
        "/api/v1/public/resumes/parse",
        data={"job_id": job1_id},
        files={"file": ("riya.pdf", pdf, "application/pdf")},
    )
    assert parse_resp.status_code == 200
    resume_id = parse_resp.json()["resume_id"]

    base_payload = {
        "resume_id": resume_id,
        "full_name": "Riya Verma",
        "email": "riya.verma@example.com",
        "phone": "9876543210",
        "location": "Pune",
        "total_experience_years": 2.0,
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "education": [{"degree": "B.Tech CS", "institution": "COEP", "graduation_year": 2022}],
        "work_experience": [],
        "projects": [],
    }

    # Must reject without explicit confirmation.
    unconfirmed = client.post(
        f"/api/v1/public/jobs/{job1_id}/applications",
        json={**base_payload, "confirmed": False},
    )
    assert unconfirmed.status_code == 422

    # Confirmed submission succeeds.
    submit1 = client.post(
        f"/api/v1/public/jobs/{job1_id}/applications",
        json={**base_payload, "confirmed": True},
    )
    assert submit1.status_code == 201
    assert submit1.json()["reference_code"].startswith("APP-")
    assert submit1.json()["status"] == "application_received"

    # Duplicate submission to same job is rejected.
    dup = client.post(
        f"/api/v1/public/jobs/{job1_id}/applications",
        json={**base_payload, "confirmed": True},
    )
    assert dup.status_code == 409

    # Applying to a second job reuses the centralized candidate profile without duplicating it.
    parse_resp2 = client.post(
        "/api/v1/public/resumes/parse",
        data={"job_id": job2_id},
        files={"file": ("riya2.pdf", pdf, "application/pdf")},
    )
    submit2 = client.post(
        f"/api/v1/public/jobs/{job2_id}/applications",
        json={**base_payload, "resume_id": parse_resp2.json()["resume_id"], "confirmed": True},
    )
    assert submit2.status_code == 201
    candidate_count = db_session.scalar(select(func.count()).select_from(Candidate))
    assert candidate_count == 1


def test_recruiter_manual_and_bulk_resume_upload_and_dashboard_counts(client: TestClient) -> None:
    job1_id, _job2_id = _setup_recruiter_and_jobs(client, "alice@acme.com", "Acme Org")

    # Manual single parse + confirm save
    manual_pdf = _make_pdf(["Karan Patel", "karan@example.com", "Skills", "Python, Docker"])
    parsed = client.post(
        "/api/v1/resumes/parse",
        data={"job_id": job1_id},
        files={"file": ("karan.pdf", manual_pdf, "application/pdf")},
    ).json()

    manual_app = client.post(
        "/api/v1/applications/manual",
        json={
            "job_id": job1_id,
            "resume_id": parsed["resume_id"],
            "full_name": "Karan Patel",
            "email": "karan@example.com",
            "skills": ["Python", "Docker"],
            "confirmed": True,
        },
    )
    assert manual_app.status_code == 201
    assert manual_app.json()["source"] == "recruiter_upload"

    # Bulk upload: 1 complete PDF, 1 duplicate PDF (Karan), 1 incomplete DOCX (no contact), 1 bad file.
    complete_pdf = _make_pdf(["Neha Singh", "neha@example.com", "Skills", "React, TypeScript"])
    incomplete_docx = _make_docx(["Skills", "Python, SQL"])
    bulk_resp = client.post(
        f"/api/v1/jobs/{job1_id}/resumes",
        files=[
            ("files", ("neha.pdf", complete_pdf, "application/pdf")),
            ("files", ("karan_dup.pdf", manual_pdf, "application/pdf")),
            (
                "files",
                (
                    "incomplete.docx",
                    incomplete_docx,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            ),
            ("files", ("notes.txt", b"plain text", "text/plain")),
        ],
    )
    assert bulk_resp.status_code == 200
    bulk_data = bulk_resp.json()
    assert bulk_data["total_files"] == 4
    assert bulk_data["created_count"] == 1
    assert bulk_data["duplicate_count"] == 1
    assert bulk_data["needs_review_count"] == 1
    assert bulk_data["failed_count"] == 1

    # Verify live dashboard counts and applications listing.
    dash = client.get("/api/v1/dashboard/summary").json()
    assert dash["total_applications"] == 2
    assert dash["manual_uploads"] == 2
    assert dash["portal_applications"] == 0

    apps = client.get("/api/v1/applications").json()
    assert apps["total"] == 2

    # Cross-org isolation
    client.cookies.clear()
    _setup_recruiter_and_jobs(client, "bob@beta.com", "Beta Org")
    assert client.get("/api/v1/applications").json()["total"] == 0
    assert client.get(f"/api/v1/applications/{manual_app.json()['id']}").status_code == 404

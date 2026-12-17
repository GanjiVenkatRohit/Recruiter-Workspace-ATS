from io import BytesIO

import fitz
from docx import Document
from fastapi.testclient import TestClient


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


def test_full_e2e_dual_portal_analytics_and_audit_logs(client: TestClient) -> None:
    # 1. Recruiter registers
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Lead Recruiter",
            "email": "lead@acme.com",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "organization_name": "Acme Corp",
        },
    )
    assert reg.status_code == 201

    # 2. Recruiter creates & publishes job + saves evaluation rules
    job_resp = client.post(
        "/api/v1/jobs",
        json={
            "title": "Full Stack Engineer",
            "department": "Engineering",
            "location": "Remote",
            "employment_type": "full_time",
            "description": "Build React and FastAPI recruitment software.",
            "min_experience_years": 2,
            "max_experience_years": 6,
            "publish_immediately": True,
        },
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["id"]

    rules_resp = client.put(
        f"/api/v1/jobs/{job_id}/rules",
        json={
            "min_experience_years": 2.0,
            "mandatory_skills": ["Python", "FastAPI"],
            "preferred_skills": [{"skill": "React", "weight": 1.0}],
            "required_education_keywords": ["B.Tech"],
            "shortlist_score_threshold": 60.0,
        },
    )
    assert rules_resp.status_code == 200

    # 3. Public candidate discovers job, parses PDF resume, edits & confirms submission
    recruiter_cookies = dict(client.cookies)
    client.cookies.clear()

    public_jobs = client.get("/api/v1/public/jobs").json()
    assert public_jobs["total"] == 1

    cand_pdf = _make_pdf(
        [
            "Sneha Iyer",
            "sneha.iyer@example.com | 9876543210",
            "Skills",
            "Python, FastAPI, React, PostgreSQL",
            "Experience",
            "Software Engineer at TechCo (Jan 2022 - Jan 2025)",
            "Education",
            "B.Tech Computer Science, 2021",
        ]
    )
    parsed_public = client.post(
        "/api/v1/public/resumes/parse",
        data={"job_id": job_id},
        files={"file": ("sneha.pdf", cand_pdf, "application/pdf")},
    )
    assert parsed_public.status_code == 200
    public_resume_id = parsed_public.json()["resume_id"]
    extracted = parsed_public.json()["extracted_data"]

    submit_public = client.post(
        f"/api/v1/public/jobs/{job_id}/applications",
        json={
            "resume_id": public_resume_id,
            "full_name": extracted["full_name"],
            "email": extracted["email"],
            "phone": extracted["phone"],
            "location": "Remote",
            "total_experience_years": extracted["total_experience_years"],
            "skills": extracted["skills"],
            "education": extracted["education"],
            "work_experience": extracted["work_experience"],
            "projects": extracted["projects"],
            "confirmed": True,
        },
    )
    assert submit_public.status_code == 201
    portal_app_id = submit_public.json()["application_id"]

    # 4. Recruiter logs back in (restores session) and uploads a manual DOCX candidate (not matching FastAPI)
    client.cookies.update(recruiter_cookies)
    manual_docx = _make_docx(
        [
            "Rohan Nair",
            "rohan@example.com",
            "Skills",
            "Java, SQL",
            "Experience",
            "Junior Developer at LegacyInc (Jan 2024 - Jan 2025)",
            "Education",
            "B.Tech IT, 2023",
        ]
    )
    parsed_manual = client.post(
        "/api/v1/resumes/parse",
        data={"job_id": job_id},
        files={
            "file": (
                "rohan.docx",
                manual_docx,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    ).json()

    manual_app = client.post(
        "/api/v1/applications/manual",
        json={
            "job_id": job_id,
            "resume_id": parsed_manual["resume_id"],
            "full_name": "Rohan Nair",
            "email": "rohan@example.com",
            "total_experience_years": 1.0,
            "skills": ["Java", "SQL"],
            "education": [{"degree": "B.Tech IT", "graduation_year": 2023}],
            "confirmed": True,
        },
    )
    assert manual_app.status_code == 201
    manual_app_id = manual_app.json()["id"]

    # 5. Run evaluations, download resume, update status, and check analytics & audit logs
    eval_run = client.post(f"/api/v1/jobs/{job_id}/evaluations/run").json()
    assert eval_run["evaluated_count"] == 2
    assert eval_run["shortlisted_count"] == 1
    assert eval_run["not_matched_count"] == 1

    assert client.get(f"/api/v1/resumes/{public_resume_id}/download").status_code == 200
    assert (
        client.patch(
            f"/api/v1/applications/{portal_app_id}",
            json={"status": "shortlisted"},
        ).status_code
        == 200
    )

    # Check job analytics
    analytics = client.get(f"/api/v1/jobs/{job_id}/analytics").json()
    assert analytics["total_applications"] == 2
    assert analytics["portal_applications"] == 1
    assert analytics["manual_uploads"] == 1
    assert analytics["by_evaluation_category"]["shortlisted"] == 1
    assert analytics["by_evaluation_category"]["not_matched"] == 1
    assert analytics["by_status"]["shortlisted"] == 1
    assert analytics["by_status"]["application_received"] == 1

    # Check dashboard summary & audit logs
    dash = client.get("/api/v1/dashboard/summary").json()
    assert dash["active_jobs"] == 1
    assert dash["total_applications"] == 2
    assert dash["portal_applications"] == 1
    assert dash["manual_uploads"] == 1
    assert dash["shortlisted_candidates"] == 1
    assert dash["not_matched_candidates"] == 1
    assert len(dash["recent_activities"]) >= 5

    audit_resp = client.get("/api/v1/audit-logs").json()
    actions = {item["action"] for item in audit_resp["items"]}
    assert {
        "recruiter_registered",
        "job_published",
        "evaluation_rules_updated",
        "job_evaluations_run",
        "resume_downloaded",
        "application_status_changed",
    }.issubset(actions)

    # Ensure audit logs remain isolated per organization
    client.cookies.clear()
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Other Recruiter",
            "email": "other@beta.com",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "organization_name": "Beta Org",
        },
    )
    assert client.get(f"/api/v1/jobs/{job_id}/analytics").status_code == 404
    beta_audits = client.get("/api/v1/audit-logs").json()
    assert all(item["resource_id"] != job_id for item in beta_audits["items"])
    assert manual_app_id is not None

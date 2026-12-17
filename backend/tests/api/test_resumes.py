from io import BytesIO

import fitz
from docx import Document
from fastapi.testclient import TestClient


def _make_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    lines = [
        "Priya Sharma",
        "priya.sharma@example.com | 9876543210",
        "Skills",
        "Python, FastAPI, PostgreSQL, React",
        "Experience",
        "Software Engineer at CloudCorp (2022 - 2024)",
        "Education",
        "B.Tech Information Technology, XYZ University, 2021",
    ]
    y = 50
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 16
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx() -> bytes:
    doc = Document()
    doc.add_paragraph("Arjun Mehta")
    doc.add_paragraph("arjun@example.com | +1 415 555 0199")
    doc.add_paragraph("Skills")
    doc.add_paragraph("JavaScript, React, Node.js, Docker")
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _register_and_create_job(client: TestClient, email: str, org_name: str) -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Recruiter User",
            "email": email,
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "organization_name": org_name,
        },
    )
    assert reg.status_code == 201
    job_resp = client.post(
        "/api/v1/jobs",
        json={
            "title": "Backend Engineer",
            "description": "Develop FastAPI backend APIs and PostgreSQL models.",
            "publish_immediately": True,
        },
    )
    assert job_resp.status_code == 201
    return job_resp.json()["id"]


def test_public_resume_parse_pdf_and_docx(client: TestClient) -> None:
    job_id = _register_and_create_job(client, "alice@acme.com", "Acme Org")
    client.cookies.clear()

    pdf_resp = client.post(
        "/api/v1/public/resumes/parse",
        data={"job_id": job_id},
        files={"file": ("priya_resume.pdf", _make_pdf(), "application/pdf")},
    )
    assert pdf_resp.status_code == 200
    pdf_body = pdf_resp.json()
    assert pdf_body["upload_source"] == "candidate_portal"
    assert pdf_body["processing_status"] == "extracted"
    assert pdf_body["extracted_data"]["full_name"] == "Priya Sharma"
    assert pdf_body["extracted_data"]["email"] == "priya.sharma@example.com"
    assert "FastAPI" in pdf_body["extracted_data"]["skills"]

    docx_resp = client.post(
        "/api/v1/public/resumes/parse",
        files={
            "file": (
                "arjun.docx",
                _make_docx(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_resp.status_code == 200
    docx_body = docx_resp.json()
    assert docx_body["file_type"] == "docx"
    assert docx_body["extracted_data"]["full_name"] == "Arjun Mehta"
    assert "React" in docx_body["extracted_data"]["skills"]


def test_resume_upload_rejects_invalid_empty_and_spoofed_files(client: TestClient) -> None:
    bad_ext = client.post(
        "/api/v1/public/resumes/parse",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    empty_file = client.post(
        "/api/v1/public/resumes/parse",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert empty_file.status_code == 400

    spoofed_pdf = client.post(
        "/api/v1/public/resumes/parse",
        files={"file": ("fake.pdf", b"not actually a pdf file", "application/pdf")},
    )
    assert spoofed_pdf.status_code == 422


def test_recruiter_resume_upload_metadata_download_and_org_isolation(client: TestClient) -> None:
    job_id = _register_and_create_job(client, "alice@acme.com", "Acme Org")
    pdf_bytes = _make_pdf()

    upload_resp = client.post(
        "/api/v1/resumes/parse",
        data={"job_id": job_id},
        files={"file": ("../Priya_CV.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_resp.status_code == 200
    resume_id = upload_resp.json()["resume_id"]
    assert upload_resp.json()["upload_source"] == "recruiter_upload"
    assert upload_resp.json()["original_filename"] == "Priya_CV.pdf"

    meta_resp = client.get(f"/api/v1/resumes/{resume_id}")
    assert meta_resp.status_code == 200
    assert "storage_key" not in meta_resp.json()

    dl_resp = client.get(f"/api/v1/resumes/{resume_id}/download")
    assert dl_resp.status_code == 200
    assert dl_resp.content == pdf_bytes
    assert 'filename="Priya_CV.pdf"' in dl_resp.headers["content-disposition"]

    # Unauthenticated user cannot download or view resume metadata.
    client.cookies.clear()
    assert client.get(f"/api/v1/resumes/{resume_id}").status_code == 401
    assert client.get(f"/api/v1/resumes/{resume_id}/download").status_code == 401

    # Recruiter in another organization cannot access Alice's resume.
    _register_and_create_job(client, "bob@beta.com", "Beta Org")
    assert client.get(f"/api/v1/resumes/{resume_id}").status_code == 404
    assert client.get(f"/api/v1/resumes/{resume_id}/download").status_code == 404

from io import BytesIO

import fitz
from docx import Document

from app.modules.extraction.normalizer import extract_and_normalize_resume


def _build_pdf_bytes(lines: list[str]) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 16
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _build_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


SAMPLE_RESUME_LINES = [
    "Rohit Ganji",
    "rohit.ganji@example.com | +91 98765 43210",
    "Skills",
    "Python, FastAPI, React, PostgreSQL, Docker",
    "Experience",
    "Backend Engineer at WorkSphere (Jan 2023 - Jan 2025)",
    "- Built REST APIs with FastAPI and PostgreSQL.",
    "Education",
    "B.Tech Computer Science, ABC Institute of Technology, 2022",
    "Projects",
    "Recruiter Workspace: Rule-based ATS built with Python and React.",
]


def test_pdf_extraction_parses_all_core_sections() -> None:
    pdf_bytes = _build_pdf_bytes(SAMPLE_RESUME_LINES)
    raw_text, data = extract_and_normalize_resume(pdf_bytes, "pdf")

    assert "Rohit Ganji" in raw_text
    assert data.full_name == "Rohit Ganji"
    assert data.email == "rohit.ganji@example.com"
    assert data.phone is not None and "98765" in data.phone
    assert {"Python", "FastAPI", "React", "PostgreSQL", "Docker"}.issubset(set(data.skills))
    assert data.total_experience_years == 2.1
    assert len(data.work_experience) == 1
    assert data.work_experience[0].company == "WorkSphere"
    assert len(data.education) == 1
    assert data.education[0].graduation_year == 2022
    assert len(data.projects) == 1
    assert data.projects[0].name == "Recruiter Workspace"
    assert data.uncertain_fields == []


def test_docx_extraction_handles_missing_contact_details_without_inventing() -> None:
    docx_bytes = _build_docx_bytes(
        [
            "Skills",
            "Python, SQL",
        ]
    )
    _raw_text, data = extract_and_normalize_resume(docx_bytes, "docx")

    assert data.full_name is None
    assert data.email is None
    assert data.phone is None
    assert set(data.skills) == {"Python", "SQL"}
    assert "full_name" in data.uncertain_fields
    assert "email" in data.uncertain_fields
    assert "phone" in data.uncertain_fields

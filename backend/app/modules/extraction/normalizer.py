from pydantic import BaseModel, Field

from app.modules.extraction.docx_parser import extract_text_from_docx
from app.modules.extraction.field_extractor import (
    extract_education,
    extract_email,
    extract_experience,
    extract_full_name,
    extract_phone,
    extract_projects,
    split_sections,
)
from app.modules.extraction.pdf_parser import extract_text_from_pdf
from app.modules.extraction.skills_dict import extract_skills

PARSER_VERSION = "deterministic-v1"


class ExtractedEducation(BaseModel):
    degree: str
    institution: str | None = None
    graduation_year: int | None = None


class ExtractedExperience(BaseModel):
    designation: str | None = None
    company: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    description: str | None = None


class ExtractedProject(BaseModel):
    name: str
    description: str | None = None


class ExtractedResumeData(BaseModel):
    """Normalized structured resume fields returned for review (never auto-submitted)."""

    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    skills: list[str] = Field(default_factory=list)
    total_experience_years: float | None = None
    education: list[ExtractedEducation] = Field(default_factory=list)
    work_experience: list[ExtractedExperience] = Field(default_factory=list)
    projects: list[ExtractedProject] = Field(default_factory=list)
    uncertain_fields: list[str] = Field(default_factory=list)


def extract_and_normalize_resume(file_bytes: bytes, file_type: str) -> tuple[str, ExtractedResumeData]:
    """Extract raw text and normalize structured resume fields deterministically."""
    if file_type == "pdf":
        raw_text = extract_text_from_pdf(file_bytes)
    elif file_type == "docx":
        raw_text = extract_text_from_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    sections = split_sections(lines)

    full_name = extract_full_name(lines)
    email = extract_email(raw_text)
    phone = extract_phone(raw_text)
    skills = extract_skills(raw_text)
    education_raw = extract_education(sections.get("education", []))
    experience_raw, total_exp = extract_experience(sections.get("experience", []))
    projects_raw = extract_projects(sections.get("projects", []))

    uncertain_fields: list[str] = []
    if len(raw_text) < 40:
        uncertain_fields.append("resume_text")
    if not full_name:
        uncertain_fields.append("full_name")
    if not email:
        uncertain_fields.append("email")
    if not phone:
        uncertain_fields.append("phone")
    if not skills:
        uncertain_fields.append("skills")
    if not education_raw:
        uncertain_fields.append("education")
    if not experience_raw:
        uncertain_fields.append("work_experience")

    normalized = ExtractedResumeData(
        full_name=full_name,
        email=email,
        phone=phone,
        skills=skills,
        total_experience_years=total_exp,
        education=[ExtractedEducation(**item) for item in education_raw],
        work_experience=[ExtractedExperience(**item) for item in experience_raw],
        projects=[ExtractedProject(**item) for item in projects_raw],
        uncertain_fields=uncertain_fields,
    )
    return raw_text, normalized

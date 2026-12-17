import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.applications.models import Application
from app.modules.candidates.models import Candidate


class CandidateRepository:
    """Data-access operations for centralized candidate profiles."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id_for_org(
        self,
        candidate_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> Candidate | None:
        stmt = (
            select(Candidate)
            .options(joinedload(Candidate.applications).joinedload(Application.job))
            .where(
                Candidate.id == candidate_id,
                Candidate.organization_id == organization_id,
            )
        )
        return self.db.scalar(stmt)

    def get_by_email_for_org(
        self,
        organization_id: uuid.UUID,
        email: str,
    ) -> Candidate | None:
        normalized = email.strip().lower()
        stmt = select(Candidate).where(
            Candidate.organization_id == organization_id,
            Candidate.email == normalized,
        )
        return self.db.scalar(stmt)

    def list_for_org(
        self,
        *,
        organization_id: uuid.UUID,
        search: str | None = None,
        skill: str | None = None,
        sort_by: str = "updated_at",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Candidate], int]:
        conditions = [Candidate.organization_id == organization_id]
        if search and search.strip():
            term = f"%{search.strip()}%"
            conditions.append(
                or_(
                    Candidate.full_name.ilike(term),
                    Candidate.email.ilike(term),
                    Candidate.location.ilike(term),
                )
            )

        stmt = select(Candidate).where(*conditions)
        if sort_by == "name":
            stmt = stmt.order_by(Candidate.full_name.asc())
        elif sort_by == "experience":
            stmt = stmt.order_by(Candidate.total_experience_years.desc().nullslast())
        else:
            stmt = stmt.order_by(Candidate.updated_at.desc())

        candidates = list(self.db.scalars(stmt).all())
        if skill and skill.strip():
            target = skill.strip().lower()
            candidates = [
                cand
                for cand in candidates
                if any(target in str(s).lower() for s in (cand.skills or []))
            ]

        total = len(candidates)
        start = (page - 1) * page_size
        return candidates[start : start + page_size], total

    def save(self, candidate: Candidate) -> Candidate:
        self.db.add(candidate)
        self.db.flush()
        return candidate

    def upsert_for_org(
        self,
        *,
        organization_id: uuid.UUID,
        full_name: str,
        email: str,
        phone: str | None,
        location: str | None,
        total_experience_years: float | None,
        skills: list[str],
        education: list[dict],
        work_experience: list[dict],
        projects: list[dict],
    ) -> Candidate:
        normalized_email = email.strip().lower()
        candidate = self.get_by_email_for_org(organization_id, normalized_email)
        if candidate is None:
            candidate = Candidate(
                organization_id=organization_id,
                full_name=full_name.strip(),
                email=normalized_email,
                phone=phone,
                location=location,
                total_experience_years=total_experience_years,
                skills=skills,
                education=education,
                work_experience=work_experience,
                projects=projects,
            )
            self.db.add(candidate)
        else:
            candidate.full_name = full_name.strip()
            if phone is not None:
                candidate.phone = phone
            if location is not None:
                candidate.location = location
            if total_experience_years is not None:
                candidate.total_experience_years = total_experience_years
            if skills:
                candidate.skills = list(dict.fromkeys([*candidate.skills, *skills]))
            if education:
                candidate.education = education
            if work_experience:
                candidate.work_experience = work_experience
            if projects:
                candidate.projects = projects
            self.db.add(candidate)

        self.db.flush()
        return candidate

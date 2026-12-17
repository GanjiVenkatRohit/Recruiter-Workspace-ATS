import re
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.organizations.models import Organization


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return cleaned or "workspace"


class OrganizationRepository:
    """Data-access operations for organizations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_slug(self, slug: str) -> Organization | None:
        return self.db.scalar(select(Organization).where(Organization.slug == slug))

    def create(self, name: str) -> Organization:
        base_slug = _slugify(name)[:140]
        slug = f"{base_slug}-{secrets.token_hex(3)}"
        while self.get_by_slug(slug) is not None:
            slug = f"{base_slug}-{secrets.token_hex(3)}"

        org = Organization(name=name.strip(), slug=slug)
        self.db.add(org)
        self.db.flush()
        return org

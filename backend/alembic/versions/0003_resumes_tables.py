"""Create resumes and resume_extractions tables

Revision ID: 0003_resumes_tables
Revises: 0002_jobs_table
Create Date: 2026-12-16 18:45:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_resumes_tables"
down_revision: Union[str, None] = "0002_jobs_table"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "resumes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("uploaded_by_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=128), nullable=False),
        sa.Column("file_type", sa.String(length=16), nullable=False),
        sa.Column("mime_type", sa.String(length=150), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
        sa.Column("upload_source", sa.String(length=32), nullable=False),
        sa.Column("processing_status", sa.String(length=32), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )
    op.create_index(op.f("ix_resumes_organization_id"), "resumes", ["organization_id"], unique=False)
    op.create_index(op.f("ix_resumes_sha256_checksum"), "resumes", ["sha256_checksum"], unique=False)
    op.create_index(
        op.f("ix_resumes_uploaded_by_user_id"),
        "resumes",
        ["uploaded_by_user_id"],
        unique=False,
    )

    op.create_table(
        "resume_extractions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("resume_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("extracted_data", sa.JSON(), nullable=False),
        sa.Column("uncertain_fields", sa.JSON(), nullable=False),
        sa.Column("parser_version", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_resume_extractions_resume_id"),
        "resume_extractions",
        ["resume_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_resume_extractions_resume_id"), table_name="resume_extractions")
    op.drop_table("resume_extractions")
    op.drop_index(op.f("ix_resumes_uploaded_by_user_id"), table_name="resumes")
    op.drop_index(op.f("ix_resumes_sha256_checksum"), table_name="resumes")
    op.drop_index(op.f("ix_resumes_organization_id"), table_name="resumes")
    op.drop_table("resumes")

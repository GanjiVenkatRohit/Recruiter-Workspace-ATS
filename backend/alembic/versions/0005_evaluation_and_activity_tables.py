"""Create recruiter_notes, candidate_activities, and evaluation tables

Revision ID: 0005_evaluation_and_activity
Revises: 0004_candidates_and_applications
Create Date: 2026-12-16 19:30:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_evaluation_and_activity"
down_revision: Union[str, None] = "0004_candidates_and_applications"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recruiter_notes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("author_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["author_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_recruiter_notes_application_id"),
        "recruiter_notes",
        ["application_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_recruiter_notes_organization_id"),
        "recruiter_notes",
        ["organization_id"],
        unique=False,
    )

    op.create_table(
        "candidate_activities",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_candidate_activities_application_id"),
        "candidate_activities",
        ["application_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_candidate_activities_organization_id"),
        "candidate_activities",
        ["organization_id"],
        unique=False,
    )

    op.create_table(
        "evaluation_rule_versions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("job_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("min_experience_years", sa.Float(), nullable=True),
        sa.Column("mandatory_skills", sa.JSON(), nullable=False),
        sa.Column("preferred_skills", sa.JSON(), nullable=False),
        sa.Column("required_education_keywords", sa.JSON(), nullable=False),
        sa.Column("preferred_locations", sa.JSON(), nullable=False),
        sa.Column("shortlist_score_threshold", sa.Float(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_evaluation_rule_versions_is_active"),
        "evaluation_rule_versions",
        ["is_active"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluation_rule_versions_job_id"),
        "evaluation_rule_versions",
        ["job_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluation_rule_versions_organization_id"),
        "evaluation_rule_versions",
        ["organization_id"],
        unique=False,
    )

    op.create_table(
        "evaluation_results",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("rule_version_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("preferred_skills_score", sa.Float(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("summary_reason", sa.Text(), nullable=False),
        sa.Column("is_overridden", sa.Boolean(), nullable=False),
        sa.Column("override_category", sa.String(length=32), nullable=True),
        sa.Column("override_reason", sa.Text(), nullable=True),
        sa.Column("overridden_by_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("overridden_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["overridden_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["rule_version_id"], ["evaluation_rule_versions.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_evaluation_results_application_id"),
        "evaluation_results",
        ["application_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluation_results_category"),
        "evaluation_results",
        ["category"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluation_results_organization_id"),
        "evaluation_results",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluation_results_rule_version_id"),
        "evaluation_results",
        ["rule_version_id"],
        unique=False,
    )

    op.create_table(
        "evaluation_details",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("evaluation_result_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("criterion_key", sa.String(length=64), nullable=False),
        sa.Column("criterion_label", sa.String(length=120), nullable=False),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("max_score", sa.Float(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["evaluation_result_id"], ["evaluation_results.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_evaluation_details_evaluation_result_id"),
        "evaluation_details",
        ["evaluation_result_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_evaluation_details_evaluation_result_id"), table_name="evaluation_details")
    op.drop_table("evaluation_details")
    op.drop_index(op.f("ix_evaluation_results_rule_version_id"), table_name="evaluation_results")
    op.drop_index(op.f("ix_evaluation_results_organization_id"), table_name="evaluation_results")
    op.drop_index(op.f("ix_evaluation_results_category"), table_name="evaluation_results")
    op.drop_index(op.f("ix_evaluation_results_application_id"), table_name="evaluation_results")
    op.drop_table("evaluation_results")
    op.drop_index(op.f("ix_evaluation_rule_versions_organization_id"), table_name="evaluation_rule_versions")
    op.drop_index(op.f("ix_evaluation_rule_versions_job_id"), table_name="evaluation_rule_versions")
    op.drop_index(op.f("ix_evaluation_rule_versions_is_active"), table_name="evaluation_rule_versions")
    op.drop_table("evaluation_rule_versions")
    op.drop_index(op.f("ix_candidate_activities_organization_id"), table_name="candidate_activities")
    op.drop_index(op.f("ix_candidate_activities_application_id"), table_name="candidate_activities")
    op.drop_table("candidate_activities")
    op.drop_index(op.f("ix_recruiter_notes_organization_id"), table_name="recruiter_notes")
    op.drop_index(op.f("ix_recruiter_notes_application_id"), table_name="recruiter_notes")
    op.drop_table("recruiter_notes")

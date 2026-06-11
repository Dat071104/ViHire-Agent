"""create Phase 2 DB foundation tables

Revision ID: 20260611_01
Revises:
Create Date: 2026-06-11
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260611_01"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

session_status_enum = sa.Enum(
    "draft",
    "active",
    "completed",
    "archived",
    name="session_status",
    native_enum=False,
)
job_profile_status_enum = sa.Enum(
    "draft",
    "confirmed",
    "outdated",
    "archived",
    name="job_profile_status",
    native_enum=False,
)
candidate_bucket_enum = sa.Enum(
    "pending",
    "consider",
    "pass",
    "not_pass",
    "interview",
    "needs_review",
    "failed_parse",
    name="candidate_bucket",
    native_enum=False,
)
file_processing_status_enum = sa.Enum(
    "queued",
    "reading_pdf",
    "parsed",
    "extracting",
    "validating",
    "matching",
    "completed",
    "needs_review",
    "failed_parse",
    "failed_extraction",
    "duplicate_detected",
    "timeout",
    name="file_processing_status",
    native_enum=False,
)
file_processing_step_status_enum = sa.Enum(
    "queued",
    "reading_pdf",
    "parsed",
    "extracting",
    "validating",
    "matching",
    "completed",
    "needs_review",
    "failed_parse",
    "failed_extraction",
    "duplicate_detected",
    "timeout",
    name="file_processing_step_status",
    native_enum=False,
)
extraction_attempt_status_enum = sa.Enum(
    "queued",
    "reading_pdf",
    "parsed",
    "extracting",
    "validating",
    "matching",
    "completed",
    "needs_review",
    "failed_parse",
    "failed_extraction",
    "duplicate_detected",
    "timeout",
    name="extraction_attempt_status",
    native_enum=False,
)
match_status_enum = sa.Enum(
    "unavailable",
    "pending",
    "completed",
    "needs_review",
    "outdated",
    "failed",
    name="match_status",
    native_enum=False,
)
workflow_event_status_enum = sa.Enum(
    "pending",
    "completed",
    "failed",
    "skipped",
    name="workflow_event_status",
    native_enum=False,
)
workflow_checkpoint_status_enum = sa.Enum(
    "pending",
    "completed",
    "failed",
    "skipped",
    name="workflow_checkpoint_status",
    native_enum=False,
)
scoring_profile_status_enum = sa.Enum(
    "draft",
    "confirmed",
    "stale",
    "archived",
    name="scoring_profile_status",
    native_enum=False,
)


def timestamp_columns() -> tuple[sa.Column, sa.Column]:
    return (
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def upgrade() -> None:
    op.create_table(
        "hiring_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("role_slug", sa.String(length=100), nullable=True),
        sa.Column("status", session_status_enum, nullable=False),
        sa.Column("job_profile_version", sa.Integer(), nullable=False),
        sa.Column("scoring_profile_version", sa.Integer(), nullable=False),
        sa.Column("score_formula_version", sa.Integer(), nullable=False),
        sa.Column("last_rank_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("created_by", sa.String(length=255), nullable=True),
        sa.Column("session_metadata", sa.JSON(), nullable=False),
        *timestamp_columns(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "requirement_aliases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("alias", sa.String(length=255), nullable=False),
        sa.Column("canonical_name", sa.String(length=255), nullable=False),
        sa.Column("role_scope", sa.String(length=100), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("source", sa.String(length=100), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *timestamp_columns(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("alias", "role_scope", name="uq_requirement_aliases_alias_role_scope"),
    )
    op.create_table(
        "job_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=True),
        sa.Column("structured_content", sa.JSON(), nullable=False),
        sa.Column("job_profile_version", sa.Integer(), nullable=False),
        sa.Column("status", job_profile_status_enum, nullable=False),
        sa.Column("is_outdated", sa.Boolean(), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmed_by", sa.String(length=255), nullable=True),
        sa.Column("created_by", sa.String(length=255), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("hiring_session_id", "job_profile_version", name="uq_job_profiles_session_version"),
    )
    op.create_table(
        "candidate_documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_type", sa.String(length=50), nullable=True),
        sa.Column("storage_path", sa.String(length=500), nullable=True),
        sa.Column("checksum", sa.String(length=128), nullable=True),
        sa.Column("upload_batch_id", sa.String(length=100), nullable=True),
        sa.Column("source_label", sa.String(length=100), nullable=True),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "candidate_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_document_id", sa.Uuid(), nullable=True),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("current_title", sa.String(length=255), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("years_experience", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("sensitive_profile", sa.JSON(), nullable=False),
        sa.Column("structured_profile", sa.JSON(), nullable=False),
        sa.Column("is_placeholder", sa.Boolean(), nullable=False),
        sa.Column("is_outdated", sa.Boolean(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["candidate_document_id"], ["candidate_documents.id"]),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("candidate_document_id"),
    )
    op.create_table(
        "job_requirements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("job_profile_id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_name", sa.String(length=255), nullable=False),
        sa.Column("canonical_name", sa.String(length=255), nullable=True),
        sa.Column("requirement_type", sa.String(length=100), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("source", sa.String(length=100), nullable=True),
        sa.Column("is_known_taxonomy_item", sa.Boolean(), nullable=False),
        sa.Column("is_custom_requirement", sa.Boolean(), nullable=False),
        sa.Column("evidence_required", sa.Boolean(), nullable=False),
        sa.Column("evidence_policy", sa.String(length=255), nullable=True),
        sa.Column("suggested_importance", sa.String(length=50), nullable=True),
        sa.Column("confirmed_importance", sa.String(length=50), nullable=True),
        sa.Column("suggested_weight", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("confirmed_weight", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("confidence", sa.Numeric(precision=5, scale=2), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["job_profile_id"], ["job_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "session_custom_requirements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("job_profile_id", sa.Uuid(), nullable=True),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("canonical_name", sa.String(length=255), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("source", sa.String(length=100), nullable=True),
        sa.Column("suggested_importance", sa.String(length=50), nullable=True),
        sa.Column("suggested_weight", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("accepted_for_session", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["job_profile_id"], ["job_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "scoring_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("job_profile_id", sa.Uuid(), nullable=False),
        sa.Column("job_profile_version", sa.Integer(), nullable=False),
        sa.Column("scoring_profile_version", sa.Integer(), nullable=False),
        sa.Column("score_formula_version", sa.Integer(), nullable=False),
        sa.Column("total_weight", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("status", scoring_profile_status_enum, nullable=False),
        sa.Column("is_outdated", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.String(length=255), nullable=True),
        sa.Column("confirmed_by_hr", sa.String(length=255), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["job_profile_id"], ["job_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("hiring_session_id", "scoring_profile_version", name="uq_scoring_profiles_session_version"),
    )
    op.create_table(
        "scoring_profile_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scoring_profile_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_id", sa.Uuid(), nullable=False),
        sa.Column("importance_level", sa.String(length=50), nullable=True),
        sa.Column("weight_percent", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("max_points", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("evidence_policy", sa.String(length=255), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["requirement_id"], ["job_requirements.id"]),
        sa.ForeignKeyConstraint(["scoring_profile_id"], ["scoring_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "scoring_profile_id",
            "requirement_id",
            name="uq_scoring_profile_items_profile_requirement",
        ),
    )
    op.create_table(
        "candidate_rank_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("job_profile_id", sa.Uuid(), nullable=True),
        sa.Column("scoring_profile_id", sa.Uuid(), nullable=True),
        sa.Column("job_profile_version", sa.Integer(), nullable=False),
        sa.Column("scoring_profile_version", sa.Integer(), nullable=False),
        sa.Column("score_formula_version", sa.Integer(), nullable=False),
        sa.Column("ranking_mode", sa.String(length=100), nullable=True),
        sa.Column("snapshot_payload", sa.JSON(), nullable=False),
        sa.Column("valid_candidate_count", sa.Integer(), nullable=False),
        sa.Column("is_outdated", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.String(length=255), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["job_profile_id"], ["job_profiles.id"]),
        sa.ForeignKeyConstraint(["scoring_profile_id"], ["scoring_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "candidate_bucket_status",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_profile_id", sa.Uuid(), nullable=False),
        sa.Column("bucket", candidate_bucket_enum, nullable=False),
        sa.Column("rank_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("changed_by", sa.String(length=255), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["candidate_profile_id"], ["candidate_profiles.id"]),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["rank_snapshot_id"], ["candidate_rank_snapshots.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "hiring_session_id",
            "candidate_profile_id",
            name="uq_candidate_bucket_status_session_candidate",
        ),
    )
    op.create_table(
        "candidate_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_profile_id", sa.Uuid(), nullable=False),
        sa.Column("note_text", sa.Text(), nullable=False),
        sa.Column("created_by", sa.String(length=255), nullable=True),
        sa.Column("is_private", sa.Boolean(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["candidate_profile_id"], ["candidate_profiles.id"]),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "match_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_profile_id", sa.Uuid(), nullable=False),
        sa.Column("job_profile_id", sa.Uuid(), nullable=False),
        sa.Column("scoring_profile_id", sa.Uuid(), nullable=True),
        sa.Column("job_profile_version", sa.Integer(), nullable=False),
        sa.Column("scoring_profile_version", sa.Integer(), nullable=False),
        sa.Column("score_formula_version", sa.Integer(), nullable=False),
        sa.Column("status", match_status_enum, nullable=False),
        sa.Column("total_score", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("score_breakdown", sa.JSON(), nullable=False),
        sa.Column("evidence_summary", sa.JSON(), nullable=False),
        sa.Column("is_outdated", sa.Boolean(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["candidate_profile_id"], ["candidate_profiles.id"]),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["job_profile_id"], ["job_profiles.id"]),
        sa.ForeignKeyConstraint(["scoring_profile_id"], ["scoring_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "session_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("rank_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("snapshot_name", sa.String(length=255), nullable=False),
        sa.Column("snapshot_payload", sa.JSON(), nullable=False),
        sa.Column("job_profile_version", sa.Integer(), nullable=False),
        sa.Column("scoring_profile_version", sa.Integer(), nullable=False),
        sa.Column("score_formula_version", sa.Integer(), nullable=False),
        sa.Column("is_outdated", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.String(length=255), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["rank_snapshot_id"], ["candidate_rank_snapshots.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "file_processing_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_document_id", sa.Uuid(), nullable=True),
        sa.Column("candidate_profile_id", sa.Uuid(), nullable=True),
        sa.Column("status", file_processing_status_enum, nullable=False),
        sa.Column("job_type", sa.String(length=50), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(length=100), nullable=True),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("progress_payload", sa.JSON(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["candidate_document_id"], ["candidate_documents.id"]),
        sa.ForeignKeyConstraint(["candidate_profile_id"], ["candidate_profiles.id"]),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "file_processing_steps",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("file_processing_job_id", sa.Uuid(), nullable=False),
        sa.Column("step_name", sa.String(length=100), nullable=False),
        sa.Column("status", file_processing_step_status_enum, nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("detail_payload", sa.JSON(), nullable=False),
        sa.Column("error_code", sa.String(length=100), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["file_processing_job_id"], ["file_processing_jobs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("file_processing_job_id", "sequence_number", name="uq_file_processing_steps_job_sequence"),
    )
    op.create_table(
        "extraction_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("file_processing_job_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_document_id", sa.Uuid(), nullable=True),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("extractor_name", sa.String(length=100), nullable=True),
        sa.Column("model_name", sa.String(length=100), nullable=True),
        sa.Column("status", extraction_attempt_status_enum, nullable=False),
        sa.Column("raw_response_ref", sa.String(length=500), nullable=True),
        sa.Column("extracted_payload", sa.JSON(), nullable=False),
        sa.Column("confidence", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("error_code", sa.String(length=100), nullable=True),
        sa.Column("error_detail", sa.Text(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["candidate_document_id"], ["candidate_documents.id"]),
        sa.ForeignKeyConstraint(["file_processing_job_id"], ["file_processing_jobs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("file_processing_job_id", "attempt_number", name="uq_extraction_attempts_job_attempt"),
    )
    op.create_table(
        "duplicate_groups",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("group_key", sa.String(length=255), nullable=False),
        sa.Column("resolution_status", sa.String(length=100), nullable=True),
        sa.Column("canonical_candidate_profile_id", sa.Uuid(), nullable=True),
        sa.Column("member_candidate_ids", sa.JSON(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["canonical_candidate_profile_id"], ["candidate_profiles.id"]),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("hiring_session_id", "group_key", name="uq_duplicate_groups_session_key"),
    )
    op.create_table(
        "requirement_change_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("job_profile_id", sa.Uuid(), nullable=True),
        sa.Column("requirement_id", sa.Uuid(), nullable=True),
        sa.Column("scoring_profile_id", sa.Uuid(), nullable=True),
        sa.Column("change_type", sa.String(length=100), nullable=False),
        sa.Column("field_name", sa.String(length=100), nullable=True),
        sa.Column("previous_value", sa.JSON(), nullable=True),
        sa.Column("new_value", sa.JSON(), nullable=True),
        sa.Column("changed_by", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["job_profile_id"], ["job_profiles.id"]),
        sa.ForeignKeyConstraint(["requirement_id"], ["job_requirements.id"]),
        sa.ForeignKeyConstraint(["scoring_profile_id"], ["scoring_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "workflow_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_name", sa.String(length=100), nullable=False),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("status", workflow_event_status_enum, nullable=False),
        sa.Column("rank_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("error_code", sa.String(length=100), nullable=True),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["rank_snapshot_id"], ["candidate_rank_snapshots.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "workflow_checkpoints",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hiring_session_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_name", sa.String(length=100), nullable=False),
        sa.Column("checkpoint_key", sa.String(length=100), nullable=False),
        sa.Column("status", workflow_checkpoint_status_enum, nullable=False),
        sa.Column("rank_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("state_payload", sa.JSON(), nullable=False),
        sa.Column("resume_token", sa.String(length=255), nullable=True),
        sa.Column("is_outdated", sa.Boolean(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["hiring_session_id"], ["hiring_sessions.id"]),
        sa.ForeignKeyConstraint(["rank_snapshot_id"], ["candidate_rank_snapshots.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "hiring_session_id",
            "workflow_name",
            "checkpoint_key",
            name="uq_workflow_checkpoints_scope",
        ),
    )

    op.create_index("ix_job_profiles_hiring_session_id", "job_profiles", ["hiring_session_id"], unique=False)
    op.create_index("ix_candidate_documents_hiring_session_id", "candidate_documents", ["hiring_session_id"], unique=False)
    op.create_index("ix_candidate_profiles_hiring_session_id", "candidate_profiles", ["hiring_session_id"], unique=False)
    op.create_index("ix_job_requirements_job_profile_id", "job_requirements", ["job_profile_id"], unique=False)
    op.create_index("ix_job_requirements_hiring_session_id", "job_requirements", ["hiring_session_id"], unique=False)
    op.create_index("ix_session_custom_requirements_hiring_session_id", "session_custom_requirements", ["hiring_session_id"], unique=False)
    op.create_index("ix_session_custom_requirements_job_profile_id", "session_custom_requirements", ["job_profile_id"], unique=False)
    op.create_index("ix_scoring_profiles_hiring_session_id", "scoring_profiles", ["hiring_session_id"], unique=False)
    op.create_index("ix_scoring_profiles_job_profile_id", "scoring_profiles", ["job_profile_id"], unique=False)
    op.create_index("ix_scoring_profile_items_scoring_profile_id", "scoring_profile_items", ["scoring_profile_id"], unique=False)
    op.create_index("ix_scoring_profile_items_requirement_id", "scoring_profile_items", ["requirement_id"], unique=False)
    op.create_index("ix_candidate_rank_snapshots_hiring_session_id", "candidate_rank_snapshots", ["hiring_session_id"], unique=False)
    op.create_index("ix_candidate_rank_snapshots_job_profile_id", "candidate_rank_snapshots", ["job_profile_id"], unique=False)
    op.create_index("ix_candidate_rank_snapshots_scoring_profile_id", "candidate_rank_snapshots", ["scoring_profile_id"], unique=False)
    op.create_index("ix_candidate_bucket_status_hiring_session_id", "candidate_bucket_status", ["hiring_session_id"], unique=False)
    op.create_index("ix_candidate_bucket_status_candidate_profile_id", "candidate_bucket_status", ["candidate_profile_id"], unique=False)
    op.create_index("ix_candidate_notes_hiring_session_id", "candidate_notes", ["hiring_session_id"], unique=False)
    op.create_index("ix_candidate_notes_candidate_profile_id", "candidate_notes", ["candidate_profile_id"], unique=False)
    op.create_index("ix_match_results_hiring_session_id", "match_results", ["hiring_session_id"], unique=False)
    op.create_index("ix_match_results_candidate_profile_id", "match_results", ["candidate_profile_id"], unique=False)
    op.create_index("ix_match_results_job_profile_id", "match_results", ["job_profile_id"], unique=False)
    op.create_index("ix_match_results_scoring_profile_id", "match_results", ["scoring_profile_id"], unique=False)
    op.create_index("ix_session_snapshots_hiring_session_id", "session_snapshots", ["hiring_session_id"], unique=False)
    op.create_index("ix_file_processing_jobs_hiring_session_id", "file_processing_jobs", ["hiring_session_id"], unique=False)
    op.create_index("ix_file_processing_jobs_candidate_document_id", "file_processing_jobs", ["candidate_document_id"], unique=False)
    op.create_index("ix_file_processing_jobs_candidate_profile_id", "file_processing_jobs", ["candidate_profile_id"], unique=False)
    op.create_index("ix_file_processing_steps_file_processing_job_id", "file_processing_steps", ["file_processing_job_id"], unique=False)
    op.create_index("ix_extraction_attempts_file_processing_job_id", "extraction_attempts", ["file_processing_job_id"], unique=False)
    op.create_index("ix_extraction_attempts_candidate_document_id", "extraction_attempts", ["candidate_document_id"], unique=False)
    op.create_index("ix_duplicate_groups_hiring_session_id", "duplicate_groups", ["hiring_session_id"], unique=False)
    op.create_index("ix_requirement_change_logs_hiring_session_id", "requirement_change_logs", ["hiring_session_id"], unique=False)
    op.create_index("ix_requirement_change_logs_job_profile_id", "requirement_change_logs", ["job_profile_id"], unique=False)
    op.create_index("ix_requirement_change_logs_requirement_id", "requirement_change_logs", ["requirement_id"], unique=False)
    op.create_index("ix_requirement_change_logs_scoring_profile_id", "requirement_change_logs", ["scoring_profile_id"], unique=False)
    op.create_index("ix_workflow_events_hiring_session_id", "workflow_events", ["hiring_session_id"], unique=False)
    op.create_index("ix_workflow_checkpoints_hiring_session_id", "workflow_checkpoints", ["hiring_session_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_workflow_checkpoints_hiring_session_id", table_name="workflow_checkpoints")
    op.drop_index("ix_workflow_events_hiring_session_id", table_name="workflow_events")
    op.drop_index("ix_requirement_change_logs_scoring_profile_id", table_name="requirement_change_logs")
    op.drop_index("ix_requirement_change_logs_requirement_id", table_name="requirement_change_logs")
    op.drop_index("ix_requirement_change_logs_job_profile_id", table_name="requirement_change_logs")
    op.drop_index("ix_requirement_change_logs_hiring_session_id", table_name="requirement_change_logs")
    op.drop_index("ix_duplicate_groups_hiring_session_id", table_name="duplicate_groups")
    op.drop_index("ix_extraction_attempts_candidate_document_id", table_name="extraction_attempts")
    op.drop_index("ix_extraction_attempts_file_processing_job_id", table_name="extraction_attempts")
    op.drop_index("ix_file_processing_steps_file_processing_job_id", table_name="file_processing_steps")
    op.drop_index("ix_file_processing_jobs_candidate_profile_id", table_name="file_processing_jobs")
    op.drop_index("ix_file_processing_jobs_candidate_document_id", table_name="file_processing_jobs")
    op.drop_index("ix_file_processing_jobs_hiring_session_id", table_name="file_processing_jobs")
    op.drop_index("ix_session_snapshots_hiring_session_id", table_name="session_snapshots")
    op.drop_index("ix_match_results_scoring_profile_id", table_name="match_results")
    op.drop_index("ix_match_results_job_profile_id", table_name="match_results")
    op.drop_index("ix_match_results_candidate_profile_id", table_name="match_results")
    op.drop_index("ix_match_results_hiring_session_id", table_name="match_results")
    op.drop_index("ix_candidate_notes_candidate_profile_id", table_name="candidate_notes")
    op.drop_index("ix_candidate_notes_hiring_session_id", table_name="candidate_notes")
    op.drop_index("ix_candidate_bucket_status_candidate_profile_id", table_name="candidate_bucket_status")
    op.drop_index("ix_candidate_bucket_status_hiring_session_id", table_name="candidate_bucket_status")
    op.drop_index("ix_candidate_rank_snapshots_scoring_profile_id", table_name="candidate_rank_snapshots")
    op.drop_index("ix_candidate_rank_snapshots_job_profile_id", table_name="candidate_rank_snapshots")
    op.drop_index("ix_candidate_rank_snapshots_hiring_session_id", table_name="candidate_rank_snapshots")
    op.drop_index("ix_scoring_profile_items_requirement_id", table_name="scoring_profile_items")
    op.drop_index("ix_scoring_profile_items_scoring_profile_id", table_name="scoring_profile_items")
    op.drop_index("ix_scoring_profiles_job_profile_id", table_name="scoring_profiles")
    op.drop_index("ix_scoring_profiles_hiring_session_id", table_name="scoring_profiles")
    op.drop_index("ix_session_custom_requirements_job_profile_id", table_name="session_custom_requirements")
    op.drop_index("ix_session_custom_requirements_hiring_session_id", table_name="session_custom_requirements")
    op.drop_index("ix_job_requirements_hiring_session_id", table_name="job_requirements")
    op.drop_index("ix_job_requirements_job_profile_id", table_name="job_requirements")
    op.drop_index("ix_candidate_profiles_hiring_session_id", table_name="candidate_profiles")
    op.drop_index("ix_candidate_documents_hiring_session_id", table_name="candidate_documents")
    op.drop_index("ix_job_profiles_hiring_session_id", table_name="job_profiles")

    op.drop_table("workflow_checkpoints")
    op.drop_table("workflow_events")
    op.drop_table("requirement_change_logs")
    op.drop_table("duplicate_groups")
    op.drop_table("extraction_attempts")
    op.drop_table("file_processing_steps")
    op.drop_table("file_processing_jobs")
    op.drop_table("session_snapshots")
    op.drop_table("match_results")
    op.drop_table("candidate_notes")
    op.drop_table("candidate_bucket_status")
    op.drop_table("candidate_rank_snapshots")
    op.drop_table("scoring_profile_items")
    op.drop_table("scoring_profiles")
    op.drop_table("session_custom_requirements")
    op.drop_table("job_requirements")
    op.drop_table("candidate_profiles")
    op.drop_table("candidate_documents")
    op.drop_table("job_profiles")
    op.drop_table("requirement_aliases")
    op.drop_table("hiring_sessions")

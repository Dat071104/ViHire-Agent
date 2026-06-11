"""add Phase 3 action log and undo substrate

Revision ID: 20260611_02
Revises: 20260611_01
Create Date: 2026-06-11
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260611_02"
down_revision: str | None = "20260611_01"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

action_actor_enum = sa.Enum(
    "hr_user",
    "ai_assistant",
    "system",
    name="action_actor",
    native_enum=False,
)
undo_action_actor_enum = sa.Enum(
    "hr_user",
    "ai_assistant",
    "system",
    name="undo_action_actor",
    native_enum=False,
)
action_type_enum = sa.Enum(
    "move_candidate_to_bucket",
    "bulk_move_candidates",
    "add_candidate_note",
    "save_session_snapshot",
    name="action_type",
    native_enum=False,
)
action_status_enum = sa.Enum(
    "previewed",
    "confirmed",
    "executed",
    "partially_failed",
    "failed",
    "undone",
    "cancelled",
    name="action_status",
    native_enum=False,
)


def upgrade() -> None:
    op.create_table(
        "action_logs",
        sa.Column("action_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=True),
        sa.Column("actor", action_actor_enum, nullable=False),
        sa.Column("action_type", action_type_enum, nullable=False),
        sa.Column("status", action_status_enum, nullable=False),
        sa.Column("target_entity_type", sa.String(length=100), nullable=False),
        sa.Column("target_entity_id", sa.Uuid(), nullable=True),
        sa.Column("target_entity_ids", sa.JSON(), nullable=False),
        sa.Column("before_state", sa.JSON(), nullable=True),
        sa.Column("after_state", sa.JSON(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("context_payload", sa.JSON(), nullable=False),
        sa.Column("undoable", sa.Boolean(), nullable=False),
        sa.Column("error_code", sa.String(length=100), nullable=True),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("partial_failure_payload", sa.JSON(), nullable=False),
        sa.Column("undone_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("undone_by_actor", undo_action_actor_enum, nullable=True),
        sa.Column("undone_context_payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["hiring_sessions.id"]),
        sa.PrimaryKeyConstraint("action_id"),
    )
    op.create_index("ix_action_logs_session_id", "action_logs", ["session_id"], unique=False)
    op.create_index("ix_action_logs_action_type", "action_logs", ["action_type"], unique=False)
    op.create_index("ix_action_logs_status", "action_logs", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_action_logs_status", table_name="action_logs")
    op.drop_index("ix_action_logs_action_type", table_name="action_logs")
    op.drop_index("ix_action_logs_session_id", table_name="action_logs")
    op.drop_table("action_logs")

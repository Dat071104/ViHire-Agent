from __future__ import annotations

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.db.base import Base
from app.models.enums import ActionActor, ActionStatus, ActionType
from app.models.phase2_models import TimestampMixin, build_enum


class ActionLog(TimestampMixin, Base):
    __tablename__ = "action_logs"

    action_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=True, index=True)
    actor: Mapped[ActionActor] = mapped_column(
        build_enum(ActionActor, "action_actor"),
        nullable=False,
    )
    action_type: Mapped[ActionType] = mapped_column(
        build_enum(ActionType, "action_type"),
        nullable=False,
    )
    status: Mapped[ActionStatus] = mapped_column(
        build_enum(ActionStatus, "action_status"),
        nullable=False,
    )
    target_entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_entity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    target_entity_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    before_state: Mapped[dict[str, Any] | list[Any] | None] = mapped_column(JSON, nullable=True)
    after_state: Mapped[dict[str, Any] | list[Any] | None] = mapped_column(JSON, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    undoable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    partial_failure_payload: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    undone_by_actor: Mapped[ActionActor | None] = mapped_column(
        build_enum(ActionActor, "undo_action_actor"),
        nullable=True,
    )
    undone_context_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

from __future__ import annotations

from typing import Any
import uuid

from pydantic import Field, field_validator, model_validator

from app.models.enums import ActionActor, ActionStatus, ActionType, CandidateBucket
from app.schemas.phase2_state import StrictSchema


class ActionError(StrictSchema):
    code: str
    message: str
    target_id: uuid.UUID | None = None


class ActionRequest(StrictSchema):
    action_type: ActionType
    actor: ActionActor
    session_id: uuid.UUID | None = None
    candidate_id: uuid.UUID | None = None
    candidate_ids: list[uuid.UUID] = Field(default_factory=list)
    bucket: CandidateBucket | None = None
    note: str | None = None
    reason: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)

    @field_validator("candidate_ids")
    @classmethod
    def validate_candidate_ids(cls, value: list[uuid.UUID]) -> list[uuid.UUID]:
        deduped = list(dict.fromkeys(value))
        if value and not deduped:
            raise ValueError("candidate_ids must not be empty when provided.")
        return deduped

    @model_validator(mode="after")
    def validate_action_shape(self) -> ActionRequest:
        if self.action_type == ActionType.MOVE_CANDIDATE_TO_BUCKET:
            if self.candidate_id is None or self.bucket is None:
                raise ValueError("move_candidate_to_bucket requires candidate_id and bucket.")
        elif self.action_type == ActionType.BULK_MOVE_CANDIDATES:
            if not self.candidate_ids or self.bucket is None:
                raise ValueError("bulk_move_candidates requires candidate_ids and bucket.")
        elif self.action_type == ActionType.ADD_CANDIDATE_NOTE:
            if self.candidate_id is None or not self.note:
                raise ValueError("add_candidate_note requires candidate_id and note.")
        elif self.action_type == ActionType.SAVE_SESSION_SNAPSHOT:
            if self.session_id is None:
                raise ValueError("save_session_snapshot requires session_id.")
        return self


class ActionResult(StrictSchema):
    action_id: uuid.UUID
    session_id: uuid.UUID | None = None
    actor: ActionActor
    action_type: ActionType
    status: ActionStatus
    target_entity_type: str
    target_entity_id: uuid.UUID | None = None
    target_entity_ids: list[uuid.UUID] = Field(default_factory=list)
    before_state: dict[str, Any] | list[Any] | None = None
    after_state: dict[str, Any] | list[Any] | None = None
    undoable: bool
    errors: list[ActionError] = Field(default_factory=list)


class UndoRequest(StrictSchema):
    action_id: uuid.UUID
    actor: ActionActor
    context: dict[str, Any] = Field(default_factory=dict)


class UndoResult(StrictSchema):
    action_id: uuid.UUID
    actor: ActionActor
    status: ActionStatus
    undo_applied: bool
    action_type: ActionType | None = None
    restored_targets: list[uuid.UUID] = Field(default_factory=list)
    errors: list[ActionError] = Field(default_factory=list)

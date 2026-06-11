from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import ActionActor, ActionStatus, ActionType, CandidateBucket
from app.models.phase2_models import (
    CandidateBucketStatus,
    CandidateNote,
    CandidateProfile,
    HiringSession,
    SessionSnapshot,
)
from app.models.phase3_action_models import ActionLog
from app.schemas.action_executor import ActionError, ActionRequest, ActionResult, UndoResult

SAFE_ACTION_CONTEXT_KEYS = {
    "request_id",
    "preview_id",
    "command_id",
    "workflow_run_id",
    "ui_surface",
    "source",
    "action_request_id",
}
REDACTED_CONTEXT_VALUE = "[redacted]"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_jsonable(item) for item in value]
    if isinstance(value, tuple):
        return [to_jsonable(item) for item in value]
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    return value


def sanitize_action_context(context: dict[str, Any] | None) -> dict[str, Any]:
    if not context:
        return {}

    sanitized: dict[str, Any] = {}
    for key, value in context.items():
        if key not in SAFE_ACTION_CONTEXT_KEYS:
            continue

        if isinstance(value, (str, int, float, bool, type(None), uuid.UUID, datetime, Decimal, Enum)):
            sanitized[key] = to_jsonable(value)
        else:
            sanitized[key] = REDACTED_CONTEXT_VALUE

    return sanitized


class ActionExecutor:
    def __init__(self, session: Session) -> None:
        self.session = session

    def execute_action(self, request: ActionRequest) -> ActionResult:
        if request.action_type == ActionType.MOVE_CANDIDATE_TO_BUCKET:
            return self.move_candidate_to_bucket(
                candidate_id=request.candidate_id,
                bucket=request.bucket,
                actor=request.actor,
                reason=request.reason,
                context=request.context,
            )
        if request.action_type == ActionType.BULK_MOVE_CANDIDATES:
            return self.bulk_move_candidates(
                candidate_ids=request.candidate_ids,
                bucket=request.bucket,
                actor=request.actor,
                reason=request.reason,
                context=request.context,
            )
        if request.action_type == ActionType.ADD_CANDIDATE_NOTE:
            return self.add_candidate_note(
                candidate_id=request.candidate_id,
                note=request.note,
                actor=request.actor,
                reason=request.reason,
                context=request.context,
            )
        if request.action_type == ActionType.SAVE_SESSION_SNAPSHOT:
            return self.save_session_snapshot(
                session_id=request.session_id,
                actor=request.actor,
                reason=request.reason,
                context=request.context,
            )
        raise ValueError(f"Unsupported action type: {request.action_type}")

    def move_candidate_to_bucket(
        self,
        candidate_id: uuid.UUID | None,
        bucket: CandidateBucket | None,
        actor: ActionActor,
        reason: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> ActionResult:
        if candidate_id is None or bucket is None:
            raise ValueError("move_candidate_to_bucket requires candidate_id and bucket.")

        candidate = self.session.get(CandidateProfile, candidate_id)
        if candidate is None:
            action_log = self._create_action_log(
                session_id=None,
                actor=actor,
                action_type=ActionType.MOVE_CANDIDATE_TO_BUCKET,
                status=ActionStatus.FAILED,
                target_entity_type="candidate_profile",
                target_entity_id=candidate_id,
                target_entity_ids=[candidate_id],
                before_state=None,
                after_state=None,
                reason=reason,
                context=context,
                undoable=False,
                errors=[self._build_error("candidate_not_found", "Target candidate does not exist.", candidate_id)],
            )
            return self._result_from_log(action_log)

        try:
            bucket_status = self._get_bucket_status(candidate.id)
            before_state = self._serialize_bucket_state(candidate.id, bucket_status)

            if bucket_status is None:
                bucket_status = CandidateBucketStatus(
                    hiring_session_id=candidate.hiring_session_id,
                    candidate_profile_id=candidate.id,
                    bucket=bucket,
                    reason=reason,
                    changed_by=actor.value,
                )
                self.session.add(bucket_status)
            else:
                bucket_status.bucket = bucket
                bucket_status.reason = reason
                bucket_status.changed_by = actor.value

            self.session.flush()
            after_state = self._serialize_bucket_state(candidate.id, bucket_status)
            action_log = self._create_action_log(
                session_id=candidate.hiring_session_id,
                actor=actor,
                action_type=ActionType.MOVE_CANDIDATE_TO_BUCKET,
                status=ActionStatus.EXECUTED,
                target_entity_type="candidate_profile",
                target_entity_id=candidate.id,
                target_entity_ids=[candidate.id],
                before_state=before_state,
                after_state=after_state,
                reason=reason,
                context=context,
                undoable=True,
                errors=[],
            )
            return self._result_from_log(action_log)
        except Exception:
            self.session.rollback()
            raise

    def bulk_move_candidates(
        self,
        candidate_ids: list[uuid.UUID] | None,
        bucket: CandidateBucket | None,
        actor: ActionActor,
        reason: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> ActionResult:
        candidate_ids = list(dict.fromkeys(candidate_ids or []))
        if not candidate_ids or bucket is None:
            raise ValueError("bulk_move_candidates requires candidate_ids and bucket.")

        try:
            candidates = self.session.scalars(
                select(CandidateProfile).where(CandidateProfile.id.in_(candidate_ids))
            ).all()
            candidate_map = {candidate.id: candidate for candidate in candidates}

            session_id: uuid.UUID | None = None
            before_items: list[dict[str, Any]] = []
            after_items: list[dict[str, Any]] = []
            errors: list[ActionError] = []

            for candidate_id in candidate_ids:
                candidate = candidate_map.get(candidate_id)
                if candidate is None:
                    errors.append(
                        self._build_error("candidate_not_found", "Target candidate does not exist.", candidate_id)
                    )
                    continue

                if session_id is None:
                    session_id = candidate.hiring_session_id
                elif candidate.hiring_session_id != session_id:
                    errors.append(
                        self._build_error(
                            "candidate_session_mismatch",
                            "Bulk move only supports candidates from one session.",
                            candidate_id,
                        )
                    )
                    continue

                bucket_status = self._get_bucket_status(candidate.id)
                before_items.append(self._serialize_bucket_state(candidate.id, bucket_status))

                if bucket_status is None:
                    bucket_status = CandidateBucketStatus(
                        hiring_session_id=candidate.hiring_session_id,
                        candidate_profile_id=candidate.id,
                        bucket=bucket,
                        reason=reason,
                        changed_by=actor.value,
                    )
                    self.session.add(bucket_status)
                else:
                    bucket_status.bucket = bucket
                    bucket_status.reason = reason
                    bucket_status.changed_by = actor.value

                self.session.flush()
                after_items.append(self._serialize_bucket_state(candidate.id, bucket_status))

            status = ActionStatus.EXECUTED
            if errors and after_items:
                status = ActionStatus.PARTIALLY_FAILED
            elif errors:
                status = ActionStatus.FAILED

            action_log = self._create_action_log(
                session_id=session_id,
                actor=actor,
                action_type=ActionType.BULK_MOVE_CANDIDATES,
                status=status,
                target_entity_type="candidate_profile",
                target_entity_id=None,
                target_entity_ids=candidate_ids,
                before_state={"items": before_items},
                after_state={"items": after_items},
                reason=reason,
                context=context,
                undoable=bool(after_items),
                errors=errors,
            )
            return self._result_from_log(action_log)
        except Exception:
            self.session.rollback()
            raise

    def add_candidate_note(
        self,
        candidate_id: uuid.UUID | None,
        note: str | None,
        actor: ActionActor,
        reason: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> ActionResult:
        if candidate_id is None or not note:
            raise ValueError("add_candidate_note requires candidate_id and note.")

        candidate = self.session.get(CandidateProfile, candidate_id)
        if candidate is None:
            action_log = self._create_action_log(
                session_id=None,
                actor=actor,
                action_type=ActionType.ADD_CANDIDATE_NOTE,
                status=ActionStatus.FAILED,
                target_entity_type="candidate_profile",
                target_entity_id=candidate_id,
                target_entity_ids=[candidate_id],
                before_state=None,
                after_state=None,
                reason=reason,
                context=context,
                undoable=False,
                errors=[self._build_error("candidate_not_found", "Target candidate does not exist.", candidate_id)],
            )
            return self._result_from_log(action_log)

        try:
            existing_notes = self.session.scalars(
                select(CandidateNote).where(CandidateNote.candidate_profile_id == candidate.id)
            ).all()
            before_state = {
                "candidate_profile_id": str(candidate.id),
                "note_ids": [str(item.id) for item in existing_notes],
                "note_count": len(existing_notes),
            }

            note_row = CandidateNote(
                hiring_session_id=candidate.hiring_session_id,
                candidate_profile_id=candidate.id,
                note_text=note,
                created_by=actor.value,
                is_private=True,
            )
            self.session.add(note_row)
            self.session.flush()

            after_state = {
                "candidate_profile_id": str(candidate.id),
                "created_note_id": str(note_row.id),
                "note_count": len(existing_notes) + 1,
                "created_by": note_row.created_by,
                "is_private": note_row.is_private,
            }
            action_log = self._create_action_log(
                session_id=candidate.hiring_session_id,
                actor=actor,
                action_type=ActionType.ADD_CANDIDATE_NOTE,
                status=ActionStatus.EXECUTED,
                target_entity_type="candidate_profile",
                target_entity_id=candidate.id,
                target_entity_ids=[candidate.id],
                before_state=before_state,
                after_state=after_state,
                reason=reason,
                context=context,
                undoable=True,
                errors=[],
            )
            return self._result_from_log(action_log)
        except Exception:
            self.session.rollback()
            raise

    def save_session_snapshot(
        self,
        session_id: uuid.UUID | None,
        actor: ActionActor,
        reason: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> ActionResult:
        if session_id is None:
            raise ValueError("save_session_snapshot requires session_id.")

        hiring_session = self.session.get(HiringSession, session_id)
        if hiring_session is None:
            action_log = self._create_action_log(
                session_id=session_id,
                actor=actor,
                action_type=ActionType.SAVE_SESSION_SNAPSHOT,
                status=ActionStatus.FAILED,
                target_entity_type="hiring_session",
                target_entity_id=session_id,
                target_entity_ids=[session_id],
                before_state=None,
                after_state=None,
                reason=reason,
                context=context,
                undoable=False,
                errors=[self._build_error("session_not_found", "Target session does not exist.", session_id)],
            )
            return self._result_from_log(action_log)

        try:
            existing_snapshot_ids = self.session.scalars(
                select(SessionSnapshot.id).where(SessionSnapshot.hiring_session_id == session_id)
            ).all()
            before_state = {
                "snapshot_ids": [str(item) for item in existing_snapshot_ids],
                "snapshot_count": len(existing_snapshot_ids),
            }

            snapshot_payload = self._build_snapshot_payload(hiring_session)
            snapshot_name = f"action-snapshot-{len(existing_snapshot_ids) + 1}"
            snapshot = SessionSnapshot(
                hiring_session_id=hiring_session.id,
                rank_snapshot_id=hiring_session.last_rank_snapshot_id,
                snapshot_name=snapshot_name,
                snapshot_payload=snapshot_payload,
                job_profile_version=hiring_session.job_profile_version,
                scoring_profile_version=hiring_session.scoring_profile_version,
                score_formula_version=hiring_session.score_formula_version,
                created_by=actor.value,
            )
            self.session.add(snapshot)
            self.session.flush()

            after_state = {
                "snapshot_id": str(snapshot.id),
                "snapshot_name": snapshot.snapshot_name,
                "snapshot_count": len(existing_snapshot_ids) + 1,
            }
            action_log = self._create_action_log(
                session_id=hiring_session.id,
                actor=actor,
                action_type=ActionType.SAVE_SESSION_SNAPSHOT,
                status=ActionStatus.EXECUTED,
                target_entity_type="hiring_session",
                target_entity_id=hiring_session.id,
                target_entity_ids=[hiring_session.id],
                before_state=before_state,
                after_state=after_state,
                reason=reason,
                context=context,
                undoable=False,
                errors=[],
            )
            return self._result_from_log(action_log)
        except Exception:
            self.session.rollback()
            raise

    def undo_action(
        self,
        action_id: uuid.UUID,
        actor: ActionActor,
        context: dict[str, Any] | None = None,
    ) -> UndoResult:
        action_log = self.session.get(ActionLog, action_id)
        if action_log is None:
            return UndoResult(
                action_id=action_id,
                actor=actor,
                status=ActionStatus.FAILED,
                undo_applied=False,
                errors=[self._build_error("action_not_found", "Target action log does not exist.", action_id)],
            )

        if action_log.status == ActionStatus.UNDONE:
            return UndoResult(
                action_id=action_id,
                actor=actor,
                action_type=action_log.action_type,
                status=ActionStatus.CANCELLED,
                undo_applied=False,
                restored_targets=[],
                errors=[self._build_error("action_already_undone", "Action has already been undone.", action_id)],
            )

        if not action_log.undoable:
            return UndoResult(
                action_id=action_id,
                actor=actor,
                action_type=action_log.action_type,
                status=ActionStatus.CANCELLED,
                undo_applied=False,
                restored_targets=[],
                errors=[self._build_error("action_not_undoable", "Action is not undoable.", action_id)],
            )

        try:
            restored_targets: list[uuid.UUID] = []

            if action_log.action_type == ActionType.MOVE_CANDIDATE_TO_BUCKET:
                if isinstance(action_log.before_state, dict):
                    restored_targets.extend(self._restore_single_bucket_state(action_log.before_state))
            elif action_log.action_type == ActionType.BULK_MOVE_CANDIDATES:
                items = []
                if isinstance(action_log.before_state, dict):
                    items = action_log.before_state.get("items", [])
                restored_targets.extend(self._restore_bulk_bucket_state(items))
            elif action_log.action_type == ActionType.ADD_CANDIDATE_NOTE:
                if isinstance(action_log.after_state, dict):
                    restored_targets.extend(self._undo_note_creation(action_log.after_state))
            else:
                return UndoResult(
                    action_id=action_id,
                    actor=actor,
                    action_type=action_log.action_type,
                    status=ActionStatus.CANCELLED,
                    undo_applied=False,
                    restored_targets=[],
                    errors=[
                        self._build_error(
                            "undo_not_supported",
                            "Undo is not supported for this action type.",
                            action_id,
                        )
                    ],
                )

            action_log.status = ActionStatus.UNDONE
            action_log.undone_at = utc_now()
            action_log.undone_by_actor = actor
            action_log.undone_context_payload = sanitize_action_context(context)
            self.session.commit()
            self.session.refresh(action_log)

            return UndoResult(
                action_id=action_id,
                actor=actor,
                action_type=action_log.action_type,
                status=ActionStatus.UNDONE,
                undo_applied=True,
                restored_targets=restored_targets,
            )
        except Exception:
            self.session.rollback()
            raise

    def _create_action_log(
        self,
        session_id: uuid.UUID | None,
        actor: ActionActor,
        action_type: ActionType,
        status: ActionStatus,
        target_entity_type: str,
        target_entity_id: uuid.UUID | None,
        target_entity_ids: list[uuid.UUID],
        before_state: dict[str, Any] | list[Any] | None,
        after_state: dict[str, Any] | list[Any] | None,
        reason: str | None,
        context: dict[str, Any] | None,
        undoable: bool,
        errors: list[ActionError],
    ) -> ActionLog:
        action_log = ActionLog(
            session_id=session_id,
            actor=actor,
            action_type=action_type,
            status=status,
            target_entity_type=target_entity_type,
            target_entity_id=target_entity_id,
            target_entity_ids=[str(item) for item in target_entity_ids],
            before_state=to_jsonable(before_state),
            after_state=to_jsonable(after_state),
            reason=reason,
            context_payload=sanitize_action_context(context),
            undoable=undoable,
            error_code=errors[0].code if errors else None,
            error_detail="; ".join(error.message for error in errors) if errors else None,
            partial_failure_payload=[
                to_jsonable(
                    {
                        "code": error.code,
                        "message": error.message,
                        "target_id": error.target_id,
                    }
                )
                for error in errors
            ],
        )
        self.session.add(action_log)
        self.session.commit()
        self.session.refresh(action_log)
        return action_log

    def _result_from_log(self, action_log: ActionLog) -> ActionResult:
        errors = [
            ActionError(
                code=item["code"],
                message=item["message"],
                target_id=item.get("target_id"),
            )
            for item in action_log.partial_failure_payload
        ]
        return ActionResult(
            action_id=action_log.action_id,
            session_id=action_log.session_id,
            actor=action_log.actor,
            action_type=action_log.action_type,
            status=action_log.status,
            target_entity_type=action_log.target_entity_type,
            target_entity_id=action_log.target_entity_id,
            target_entity_ids=action_log.target_entity_ids,
            before_state=action_log.before_state,
            after_state=action_log.after_state,
            undoable=action_log.undoable,
            errors=errors,
        )

    def _build_error(self, code: str, message: str, target_id: uuid.UUID | None) -> ActionError:
        return ActionError(code=code, message=message, target_id=target_id)

    def _get_bucket_status(self, candidate_id: uuid.UUID) -> CandidateBucketStatus | None:
        return self.session.scalar(
            select(CandidateBucketStatus).where(CandidateBucketStatus.candidate_profile_id == candidate_id)
        )

    def _serialize_bucket_state(
        self,
        candidate_id: uuid.UUID,
        bucket_status: CandidateBucketStatus | None,
    ) -> dict[str, Any]:
        if bucket_status is None:
            return {
                "candidate_profile_id": str(candidate_id),
                "exists": False,
            }
        return {
            "candidate_profile_id": str(candidate_id),
            "exists": True,
            "bucket_status_id": str(bucket_status.id),
            "hiring_session_id": str(bucket_status.hiring_session_id),
            "bucket": bucket_status.bucket.value,
            "reason": bucket_status.reason,
            "changed_by": bucket_status.changed_by,
            "rank_snapshot_id": str(bucket_status.rank_snapshot_id) if bucket_status.rank_snapshot_id else None,
        }

    def _restore_single_bucket_state(self, state: dict[str, Any]) -> list[uuid.UUID]:
        candidate_id = uuid.UUID(state["candidate_profile_id"])
        self._restore_bucket_state(state)
        return [candidate_id]

    def _restore_bulk_bucket_state(self, items: list[dict[str, Any]]) -> list[uuid.UUID]:
        restored_targets: list[uuid.UUID] = []
        for item in items:
            candidate_id = uuid.UUID(item["candidate_profile_id"])
            self._restore_bucket_state(item)
            restored_targets.append(candidate_id)
        return restored_targets

    def _restore_bucket_state(self, state: dict[str, Any]) -> None:
        candidate_id = uuid.UUID(state["candidate_profile_id"])
        existing = self._get_bucket_status(candidate_id)
        if not state.get("exists"):
            if existing is not None:
                self.session.delete(existing)
                self.session.flush()
            return

        bucket = CandidateBucket(state["bucket"])
        hiring_session_id = uuid.UUID(state["hiring_session_id"])
        rank_snapshot_id = state.get("rank_snapshot_id")
        if existing is None:
            existing = CandidateBucketStatus(
                hiring_session_id=hiring_session_id,
                candidate_profile_id=candidate_id,
            )
            self.session.add(existing)

        existing.bucket = bucket
        existing.reason = state.get("reason")
        existing.changed_by = state.get("changed_by")
        existing.rank_snapshot_id = uuid.UUID(rank_snapshot_id) if rank_snapshot_id else None
        self.session.flush()

    def _undo_note_creation(self, after_state: dict[str, Any]) -> list[uuid.UUID]:
        candidate_id = uuid.UUID(after_state["candidate_profile_id"])
        created_note_id = after_state.get("created_note_id")
        if created_note_id:
            note_row = self.session.get(CandidateNote, uuid.UUID(created_note_id))
            if note_row is not None:
                self.session.delete(note_row)
                self.session.flush()
        return [candidate_id]

    def _build_snapshot_payload(self, hiring_session: HiringSession) -> dict[str, Any]:
        bucket_rows = self.session.scalars(
            select(CandidateBucketStatus).where(CandidateBucketStatus.hiring_session_id == hiring_session.id)
        ).all()
        note_rows = self.session.scalars(
            select(CandidateNote).where(CandidateNote.hiring_session_id == hiring_session.id)
        ).all()
        return {
            "hiring_session_id": str(hiring_session.id),
            "job_profile_version": hiring_session.job_profile_version,
            "scoring_profile_version": hiring_session.scoring_profile_version,
            "score_formula_version": hiring_session.score_formula_version,
            "last_rank_snapshot_id": str(hiring_session.last_rank_snapshot_id)
            if hiring_session.last_rank_snapshot_id
            else None,
            "candidate_buckets": [
                {
                    "candidate_profile_id": str(row.candidate_profile_id),
                    "bucket": row.bucket.value,
                    "reason": row.reason,
                    "changed_by": row.changed_by,
                }
                for row in bucket_rows
            ],
            "candidate_notes": [
                {
                    "note_id": str(row.id),
                    "candidate_profile_id": str(row.candidate_profile_id),
                    "note_text": row.note_text,
                    "created_by": row.created_by,
                }
                for row in note_rows
            ],
        }

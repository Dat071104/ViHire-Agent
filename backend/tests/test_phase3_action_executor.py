from __future__ import annotations

import json
import pytest
from pydantic import ValidationError
import uuid

from sqlalchemy import select

from app.models.enums import ActionActor, ActionStatus, ActionType, CandidateBucket
from app.models.phase2_models import CandidateBucketStatus, CandidateNote, SessionSnapshot
from app.models.phase3_action_models import ActionLog
from app.schemas.action_executor import ActionRequest
from app.schemas.phase2_state import CandidatePlaceholderCreate, HiringSessionCreate
from app.services.action_executor import ActionExecutor, REDACTED_CONTEXT_VALUE
from app.services.phase2_state_service import Phase2StateService


def create_candidate(session_factory, full_name: str = "Candidate Test") -> tuple[uuid.UUID, uuid.UUID]:
    with session_factory() as session:
        phase2 = Phase2StateService(session)
        hiring_session = phase2.create_hiring_session(HiringSessionCreate(title="Phase 3 Session"))
        candidate = phase2.create_candidate_placeholder(
            CandidatePlaceholderCreate(
                hiring_session_id=hiring_session.id,
                full_name=full_name,
            )
        )
        return hiring_session.id, candidate.id


def test_move_candidate_to_bucket_creates_action_log(session_factory) -> None:
    session_id, candidate_id = create_candidate(session_factory)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.move_candidate_to_bucket(
            candidate_id=candidate_id,
            bucket=CandidateBucket.CONSIDER,
            actor=ActionActor.HR_USER,
            reason="Shortlist review",
        )
        action_id = result.action_id

    with session_factory() as verify_session:
        bucket_row = verify_session.scalar(
            select(CandidateBucketStatus).where(CandidateBucketStatus.candidate_profile_id == candidate_id)
        )
        action_log = verify_session.get(ActionLog, action_id)

        assert bucket_row is not None
        assert bucket_row.bucket == CandidateBucket.CONSIDER
        assert action_log is not None
        assert action_log.session_id == session_id
        assert action_log.actor == ActionActor.HR_USER
        assert action_log.action_type == ActionType.MOVE_CANDIDATE_TO_BUCKET
        assert action_log.status == ActionStatus.EXECUTED
        assert action_log.undoable is True


def test_move_candidate_to_bucket_can_be_undone(session_factory) -> None:
    session_id, candidate_id = create_candidate(session_factory)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.move_candidate_to_bucket(
            candidate_id=candidate_id,
            bucket=CandidateBucket.PASS,
            actor=ActionActor.HR_USER,
        )
        undo_result = executor.undo_action(result.action_id, actor=ActionActor.HR_USER)
        assert undo_result.status == ActionStatus.UNDONE
        assert undo_result.undo_applied is True

    with session_factory() as verify_session:
        bucket_row = verify_session.scalar(
            select(CandidateBucketStatus).where(CandidateBucketStatus.candidate_profile_id == candidate_id)
        )
        action_log = verify_session.get(ActionLog, result.action_id)

        assert bucket_row is None
        assert action_log is not None
        assert action_log.status == ActionStatus.UNDONE
        assert action_log.undone_by_actor == ActionActor.HR_USER
        assert action_log.session_id == session_id


def test_bulk_move_candidates_creates_action_log(session_factory) -> None:
    with session_factory() as session:
        phase2 = Phase2StateService(session)
        hiring_session = phase2.create_hiring_session(HiringSessionCreate(title="Bulk Move Session"))
        first = phase2.create_candidate_placeholder(CandidatePlaceholderCreate(hiring_session_id=hiring_session.id))
        second = phase2.create_candidate_placeholder(CandidatePlaceholderCreate(hiring_session_id=hiring_session.id))
        executor = ActionExecutor(session)
        executor.move_candidate_to_bucket(first.id, CandidateBucket.CONSIDER, ActionActor.HR_USER)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.bulk_move_candidates(
            candidate_ids=[first.id, second.id],
            bucket=CandidateBucket.INTERVIEW,
            actor=ActionActor.AI_ASSISTANT,
            reason="Approved shortlist",
        )
        action_id = result.action_id

    with session_factory() as verify_session:
        action_log = verify_session.get(ActionLog, action_id)
        buckets = verify_session.scalars(
            select(CandidateBucketStatus).where(CandidateBucketStatus.hiring_session_id == hiring_session.id)
        ).all()

        assert action_log is not None
        assert action_log.action_type == ActionType.BULK_MOVE_CANDIDATES
        assert action_log.status == ActionStatus.EXECUTED
        assert len(action_log.target_entity_ids) == 2
        assert {bucket.bucket for bucket in buckets} == {CandidateBucket.INTERVIEW}

        before_items = {item["candidate_profile_id"]: item for item in action_log.before_state["items"]}
        after_items = {item["candidate_profile_id"]: item for item in action_log.after_state["items"]}

        assert set(before_items) == {str(first.id), str(second.id)}
        assert set(after_items) == {str(first.id), str(second.id)}
        assert before_items[str(first.id)]["exists"] is True
        assert before_items[str(first.id)]["bucket"] == CandidateBucket.CONSIDER.value
        assert before_items[str(second.id)]["exists"] is False
        assert after_items[str(first.id)]["bucket"] == CandidateBucket.INTERVIEW.value
        assert after_items[str(second.id)]["bucket"] == CandidateBucket.INTERVIEW.value


def test_bulk_undo_restores_previous_buckets(session_factory) -> None:
    with session_factory() as session:
        phase2 = Phase2StateService(session)
        hiring_session = phase2.create_hiring_session(HiringSessionCreate(title="Bulk Undo Session"))
        first = phase2.create_candidate_placeholder(CandidatePlaceholderCreate(hiring_session_id=hiring_session.id))
        second = phase2.create_candidate_placeholder(CandidatePlaceholderCreate(hiring_session_id=hiring_session.id))
        executor = ActionExecutor(session)
        executor.move_candidate_to_bucket(first.id, CandidateBucket.CONSIDER, ActionActor.HR_USER)
        executor.move_candidate_to_bucket(second.id, CandidateBucket.PASS, ActionActor.HR_USER)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.bulk_move_candidates(
            candidate_ids=[first.id, second.id],
            bucket=CandidateBucket.NOT_PASS,
            actor=ActionActor.HR_USER,
            reason="Reset decision",
        )
        undo_result = executor.undo_action(result.action_id, actor=ActionActor.HR_USER)
        assert undo_result.status == ActionStatus.UNDONE

    with session_factory() as verify_session:
        buckets = {
            row.candidate_profile_id: row.bucket
            for row in verify_session.scalars(
                select(CandidateBucketStatus).where(CandidateBucketStatus.hiring_session_id == hiring_session.id)
            ).all()
        }
        assert buckets[first.id] == CandidateBucket.CONSIDER
        assert buckets[second.id] == CandidateBucket.PASS


def test_add_candidate_note_creates_action_log(session_factory) -> None:
    _, candidate_id = create_candidate(session_factory)
    note_text = "Strong SQL project examples."

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.add_candidate_note(
            candidate_id=candidate_id,
            note=note_text,
            actor=ActionActor.HR_USER,
            context={
                "action_request_id": "req-note-1",
                "source": "candidate_workspace",
                "note_text": note_text,
                "email": "candidate@example.test",
            },
        )
        action_id = result.action_id

    with session_factory() as verify_session:
        notes = verify_session.scalars(
            select(CandidateNote).where(CandidateNote.candidate_profile_id == candidate_id)
        ).all()
        action_log = verify_session.get(ActionLog, action_id)

        assert len(notes) == 1
        assert notes[0].note_text == note_text
        assert action_log is not None
        assert action_log.action_type == ActionType.ADD_CANDIDATE_NOTE
        assert action_log.status == ActionStatus.EXECUTED
        assert action_log.after_state["created_note_id"] == str(notes[0].id)
        assert action_log.after_state["is_private"] is True
        assert "note_text" not in action_log.after_state
        assert action_log.context_payload == {
            "action_request_id": "req-note-1",
            "source": "candidate_workspace",
        }

        serialized_log_payload = json.dumps(
            {
                "before_state": action_log.before_state,
                "after_state": action_log.after_state,
                "context_payload": action_log.context_payload,
                "partial_failure_payload": action_log.partial_failure_payload,
            },
            sort_keys=True,
        )
        assert note_text not in serialized_log_payload
        assert "candidate@example.test" not in serialized_log_payload


def test_undo_note_restores_previous_note_state(session_factory) -> None:
    _, candidate_id = create_candidate(session_factory)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.add_candidate_note(
            candidate_id=candidate_id,
            note="Potential fit for interview.",
            actor=ActionActor.AI_ASSISTANT,
        )
        undo_result = executor.undo_action(result.action_id, actor=ActionActor.HR_USER)
        assert undo_result.status == ActionStatus.UNDONE

    with session_factory() as verify_session:
        notes = verify_session.scalars(
            select(CandidateNote).where(CandidateNote.candidate_profile_id == candidate_id)
        ).all()
        action_log = verify_session.get(ActionLog, result.action_id)
        assert notes == []
        assert action_log is not None
        assert action_log.status == ActionStatus.UNDONE


def test_save_session_snapshot_creates_action_log(session_factory) -> None:
    session_id, _ = create_candidate(session_factory)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.save_session_snapshot(
            session_id=session_id,
            actor=ActionActor.SYSTEM,
            reason="Checkpoint",
        )
        action_id = result.action_id

    with session_factory() as verify_session:
        snapshots = verify_session.scalars(
            select(SessionSnapshot).where(SessionSnapshot.hiring_session_id == session_id)
        ).all()
        action_logs = verify_session.scalars(select(ActionLog).where(ActionLog.session_id == session_id)).all()
        action_log = verify_session.get(ActionLog, action_id)
        assert len(snapshots) == 1
        assert len(action_logs) == 1
        assert action_log is not None
        assert action_log.action_type == ActionType.SAVE_SESSION_SNAPSHOT
        assert action_log.undoable is False
        assert action_log.status == ActionStatus.EXECUTED


def test_save_session_snapshot_cannot_be_undone(session_factory) -> None:
    session_id, _ = create_candidate(session_factory)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.save_session_snapshot(
            session_id=session_id,
            actor=ActionActor.SYSTEM,
            context={"request_id": "snapshot-undo-check"},
        )
        undo_result = executor.undo_action(
            result.action_id,
            actor=ActionActor.HR_USER,
            context={"request_id": "undo-snapshot-1"},
        )

        assert undo_result.status == ActionStatus.CANCELLED
        assert undo_result.undo_applied is False
        assert undo_result.errors[0].code == "action_not_undoable"

    with session_factory() as verify_session:
        action_log = verify_session.get(ActionLog, result.action_id)
        assert action_log is not None
        assert action_log.status == ActionStatus.EXECUTED
        assert action_log.undone_at is None


def test_unknown_action_id_returns_not_found_on_undo(session_factory) -> None:
    with session_factory() as session:
        executor = ActionExecutor(session)
        undo_result = executor.undo_action(uuid.uuid4(), actor=ActionActor.HR_USER)

    assert undo_result.status == ActionStatus.FAILED
    assert undo_result.undo_applied is False
    assert undo_result.errors[0].code == "action_not_found"


@pytest.mark.parametrize(
    "forbidden_action_type",
    [
        "delete_candidate",
        "modify_score",
        "direct_score_modification",
        "auto_reject",
        "send_email",
    ],
)
def test_unknown_action_type_is_not_accepted(forbidden_action_type: str) -> None:
    with pytest.raises(ValidationError):
        ActionRequest(
            action_type=forbidden_action_type,
            actor=ActionActor.HR_USER,
            candidate_id=uuid.uuid4(),
        )


def test_double_undo_is_blocked(session_factory) -> None:
    _, candidate_id = create_candidate(session_factory)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.move_candidate_to_bucket(
            candidate_id=candidate_id,
            bucket=CandidateBucket.CONSIDER,
            actor=ActionActor.HR_USER,
        )
        first_undo = executor.undo_action(result.action_id, actor=ActionActor.HR_USER)
        second_undo = executor.undo_action(result.action_id, actor=ActionActor.HR_USER)

        assert first_undo.status == ActionStatus.UNDONE
        assert second_undo.status == ActionStatus.CANCELLED
        assert second_undo.undo_applied is False
        assert second_undo.errors[0].code == "action_already_undone"


def test_failed_target_candidate_produces_failed_or_partial_status(session_factory) -> None:
    with session_factory() as session:
        phase2 = Phase2StateService(session)
        hiring_session = phase2.create_hiring_session(HiringSessionCreate(title="Failure Session"))
        candidate = phase2.create_candidate_placeholder(CandidatePlaceholderCreate(hiring_session_id=hiring_session.id))

    missing_candidate_id = uuid.uuid4()

    with session_factory() as session:
        executor = ActionExecutor(session)
        single_result = executor.move_candidate_to_bucket(
            candidate_id=missing_candidate_id,
            bucket=CandidateBucket.PASS,
            actor=ActionActor.HR_USER,
        )
        bulk_result = executor.bulk_move_candidates(
            candidate_ids=[candidate.id, missing_candidate_id],
            bucket=CandidateBucket.PASS,
            actor=ActionActor.HR_USER,
        )

        assert single_result.status == ActionStatus.FAILED
        assert single_result.errors[0].code == "candidate_not_found"
        assert bulk_result.status == ActionStatus.PARTIALLY_FAILED
        assert {error.code for error in bulk_result.errors} == {"candidate_not_found"}


def test_action_log_context_is_sanitized_for_execute_and_undo(session_factory) -> None:
    _, candidate_id = create_candidate(session_factory)

    with session_factory() as session:
        executor = ActionExecutor(session)
        result = executor.move_candidate_to_bucket(
            candidate_id=candidate_id,
            bucket=CandidateBucket.INTERVIEW,
            actor=ActionActor.HR_USER,
            context={
                "request_id": "req-1",
                "preview_id": "preview-1",
                "ui_surface": "candidate_drawer",
                "source": "hr_ui",
                "workflow_run_id": {"nested": "not-allowed"},
                "email": "candidate@example.test",
                "phone": "0123456789",
                "raw_cv_text": "private cv content",
                "sensitive_profile": {"age": 30},
            },
        )
        undo_result = executor.undo_action(
            result.action_id,
            actor=ActionActor.HR_USER,
            context={
                "request_id": "undo-1",
                "ui_surface": "history_panel",
                "command_id": "cmd-1",
                "action_request_id": ["nested", "not-allowed"],
                "note_text": "should not persist",
            },
        )
        assert undo_result.status == ActionStatus.UNDONE

    with session_factory() as verify_session:
        action_log = verify_session.get(ActionLog, result.action_id)
        assert action_log is not None
        assert action_log.context_payload == {
            "request_id": "req-1",
            "preview_id": "preview-1",
            "ui_surface": "candidate_drawer",
            "source": "hr_ui",
            "workflow_run_id": REDACTED_CONTEXT_VALUE,
        }
        assert action_log.undone_context_payload == {
            "request_id": "undo-1",
            "ui_surface": "history_panel",
            "command_id": "cmd-1",
            "action_request_id": REDACTED_CONTEXT_VALUE,
        }


def test_phase3_does_not_introduce_phase4_plus_features() -> None:
    assert {item.value for item in ActionType} == {
        "move_candidate_to_bucket",
        "bulk_move_candidates",
        "add_candidate_note",
        "save_session_snapshot",
    }

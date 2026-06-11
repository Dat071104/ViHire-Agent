from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.enums import FileProcessingStatus, JobProfileStatus, ScoringProfileStatus, SessionStatus
from app.models.phase2_models import (
    CandidateDocument,
    CandidateProfile,
    CandidateRankSnapshot,
    FileProcessingJob,
    HiringSession,
    JobProfile,
    JobRequirement,
    ScoringProfile,
    ScoringProfileItem,
    SessionSnapshot,
)
from app.models.phase3_action_models import ActionLog
from app.schemas.phase2_state import (
    CandidateDocumentCreate,
    CandidatePlaceholderCreate,
    CandidateRankSnapshotCreate,
    FileProcessingJobCreate,
    HiringSessionCreate,
    JobProfileConfirm,
    JobProfileDraftCreate,
    JobRequirementDraftCreate,
    ScoringProfileCreate,
    ScoringProfileItemCreate,
    SessionSnapshotCreate,
)
from app.services.phase2_state_service import Phase2StateService


def test_create_hiring_session_persists(session_factory) -> None:
    with session_factory() as session:
        service = Phase2StateService(session)
        created = service.create_hiring_session(
            HiringSessionCreate(
                title="DA Hiring Sprint",
                role_slug="data_analyst",
                created_by="hr.owner",
                session_metadata={"source": "test"},
            )
        )
        session_id = created.id

    with session_factory() as verify_session:
        persisted = verify_session.get(HiringSession, session_id)
        assert persisted is not None
        assert persisted.title == "DA Hiring Sprint"
        assert persisted.status == SessionStatus.DRAFT
        assert persisted.session_metadata["source"] == "test"


def test_save_job_profile_draft_and_confirm_version_persists(session_factory) -> None:
    with session_factory() as session:
        service = Phase2StateService(session)
        hiring_session = service.create_hiring_session(HiringSessionCreate(title="AI Engineer Search"))
        first_profile = service.save_job_profile_draft(
            JobProfileDraftCreate(
                hiring_session_id=hiring_session.id,
                title="AI Engineer v1",
                raw_text="Need Python and SQL.",
                requirements=[
                    JobRequirementDraftCreate(
                        requirement_name="Python",
                        category="technical",
                        source="jd",
                        suggested_importance="Very Important",
                    )
                ],
            )
        )
        second_profile = service.save_job_profile_draft(
            JobProfileDraftCreate(
                hiring_session_id=hiring_session.id,
                title="AI Engineer v2",
                raw_text="Need Python, SQL, and LLM ops.",
                requirements=[
                    JobRequirementDraftCreate(
                        requirement_name="SQL",
                        category="technical",
                        source="jd",
                        suggested_importance="Important",
                    )
                ],
            )
        )
        confirmed = service.confirm_job_profile_version(
            JobProfileConfirm(job_profile_id=second_profile.id, confirmed_by="hr.reviewer")
        )
        session_id = hiring_session.id
        first_profile_id = first_profile.id
        confirmed_profile_id = confirmed.id

    with session_factory() as verify_session:
        stored_session = verify_session.get(HiringSession, session_id)
        stored_first = verify_session.get(JobProfile, first_profile_id)
        stored_confirmed = verify_session.get(JobProfile, confirmed_profile_id)
        requirements = verify_session.scalars(
            select(JobRequirement).where(JobRequirement.job_profile_id == confirmed_profile_id)
        ).all()

        assert stored_session is not None
        assert stored_session.job_profile_version == 2
        assert stored_first is not None
        assert stored_first.status == JobProfileStatus.OUTDATED
        assert stored_confirmed is not None
        assert stored_confirmed.status == JobProfileStatus.CONFIRMED
        assert stored_confirmed.confirmed_by == "hr.reviewer"
        assert stored_confirmed.job_profile_version == 2
        assert len(requirements) == 1
        assert requirements[0].requirement_name == "SQL"


def test_create_candidate_placeholder_persists(session_factory) -> None:
    with session_factory() as session:
        service = Phase2StateService(session)
        hiring_session = service.create_hiring_session(HiringSessionCreate(title="BA Intake"))
        document = service.create_candidate_document(
            CandidateDocumentCreate(
                hiring_session_id=hiring_session.id,
                file_name="candidate.pdf",
                file_type="application/pdf",
            )
        )
        candidate = service.create_candidate_placeholder(
            CandidatePlaceholderCreate(
                hiring_session_id=hiring_session.id,
                candidate_document_id=document.id,
                full_name="Nguyen Van A",
                email="candidate@example.test",
                sensitive_profile={"age": 30},
                structured_profile={"skills": ["sql"]},
            )
        )
        candidate_id = candidate.id
        document_id = document.id

    with session_factory() as verify_session:
        stored_candidate = verify_session.get(CandidateProfile, candidate_id)
        stored_document = verify_session.get(CandidateDocument, document_id)
        assert stored_candidate is not None
        assert stored_document is not None
        assert stored_candidate.candidate_document_id == document_id
        assert stored_candidate.is_placeholder is True
        assert stored_candidate.sensitive_profile["age"] == 30


def test_save_session_snapshot_requires_action_executor(session_factory) -> None:
    with session_factory() as session:
        service = Phase2StateService(session)
        hiring_session = service.create_hiring_session(HiringSessionCreate(title="Snapshot Session"))
        session_id = hiring_session.id

        with pytest.raises(RuntimeError, match="ActionExecutor.save_session_snapshot"):
            service.save_session_snapshot(
                SessionSnapshotCreate(
                    hiring_session_id=hiring_session.id,
                    snapshot_name="initial-state",
                    snapshot_payload={"selected_candidate_ids": ["c1"]},
                    job_profile_version=1,
                    scoring_profile_version=2,
                    score_formula_version=3,
                    created_by="hr.snapshot",
                )
            )

    with session_factory() as verify_session:
        stored_snapshots = verify_session.scalars(
            select(SessionSnapshot).where(SessionSnapshot.hiring_session_id == session_id)
        ).all()
        action_logs = verify_session.scalars(select(ActionLog).where(ActionLog.session_id == session_id)).all()
        assert stored_snapshots == []
        assert action_logs == []


def test_create_file_processing_job_placeholder_persists(session_factory) -> None:
    with session_factory() as session:
        service = Phase2StateService(session)
        hiring_session = service.create_hiring_session(HiringSessionCreate(title="Upload Placeholder"))
        document = service.create_candidate_document(
            CandidateDocumentCreate(hiring_session_id=hiring_session.id, file_name="cv.pdf")
        )
        job = service.create_file_processing_job(
            FileProcessingJobCreate(
                hiring_session_id=hiring_session.id,
                candidate_document_id=document.id,
                status=FileProcessingStatus.QUEUED,
                progress_payload={"step": "queued"},
            )
        )
        job_id = job.id

    with session_factory() as verify_session:
        stored_job = verify_session.get(FileProcessingJob, job_id)
        assert stored_job is not None
        assert stored_job.status == FileProcessingStatus.QUEUED
        assert stored_job.progress_payload["step"] == "queued"


def test_create_scoring_profile_placeholder_persists(session_factory) -> None:
    with session_factory() as session:
        service = Phase2StateService(session)
        hiring_session = service.create_hiring_session(HiringSessionCreate(title="Scoring Profile Session"))
        profile = service.save_job_profile_draft(
            JobProfileDraftCreate(
                hiring_session_id=hiring_session.id,
                title="Data Analyst JD",
                requirements=[
                    JobRequirementDraftCreate(
                        requirement_name="Power BI",
                        category="technical",
                        source="jd",
                        suggested_importance="Important",
                    )
                ],
            )
        )
        requirement = session.scalars(
            select(JobRequirement).where(JobRequirement.job_profile_id == profile.id)
        ).one()
        scoring_profile = service.create_scoring_profile(
            ScoringProfileCreate(
                hiring_session_id=hiring_session.id,
                job_profile_id=profile.id,
                job_profile_version=profile.job_profile_version,
                score_formula_version=1,
                total_weight=Decimal("100.00"),
                items=[
                    ScoringProfileItemCreate(
                        requirement_id=requirement.id,
                        importance_level="Important",
                        weight_percent=Decimal("15.00"),
                        evidence_policy="dashboard evidence",
                    )
                ],
            )
        )
        session_id = hiring_session.id
        scoring_profile_id = scoring_profile.id

    with session_factory() as verify_session:
        stored_session = verify_session.get(HiringSession, session_id)
        stored_profile = verify_session.get(ScoringProfile, scoring_profile_id)
        stored_items = verify_session.scalars(
            select(ScoringProfileItem).where(ScoringProfileItem.scoring_profile_id == scoring_profile_id)
        ).all()

        assert stored_session is not None
        assert stored_session.scoring_profile_version == 1
        assert stored_profile is not None
        assert stored_profile.status == ScoringProfileStatus.DRAFT
        assert len(stored_items) == 1
        assert stored_items[0].weight_percent == Decimal("15.00")


def test_create_candidate_rank_snapshot_placeholder_persists(session_factory) -> None:
    with session_factory() as session:
        service = Phase2StateService(session)
        hiring_session = service.create_hiring_session(HiringSessionCreate(title="Rank Snapshot Session"))
        job_profile = service.save_job_profile_draft(
            JobProfileDraftCreate(hiring_session_id=hiring_session.id, title="BA JD")
        )
        scoring_profile = service.create_scoring_profile(
            ScoringProfileCreate(
                hiring_session_id=hiring_session.id,
                job_profile_id=job_profile.id,
                job_profile_version=job_profile.job_profile_version,
            )
        )
        snapshot = service.create_candidate_rank_snapshot(
            CandidateRankSnapshotCreate(
                hiring_session_id=hiring_session.id,
                job_profile_id=job_profile.id,
                scoring_profile_id=scoring_profile.id,
                job_profile_version=job_profile.job_profile_version,
                scoring_profile_version=scoring_profile.scoring_profile_version,
                score_formula_version=scoring_profile.score_formula_version,
                ranking_mode="placeholder",
                snapshot_payload={"ordered_candidate_ids": []},
                valid_candidate_count=0,
                created_by="rank.test",
            )
        )
        session_id = hiring_session.id
        snapshot_id = snapshot.id

    with session_factory() as verify_session:
        stored_session = verify_session.get(HiringSession, session_id)
        stored_snapshot = verify_session.get(CandidateRankSnapshot, snapshot_id)
        assert stored_session is not None
        assert stored_snapshot is not None
        assert stored_session.last_rank_snapshot_id == snapshot_id
        assert stored_snapshot.snapshot_payload["ordered_candidate_ids"] == []
        assert stored_snapshot.ranking_mode == "placeholder"

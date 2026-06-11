from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import JobProfileStatus, ScoringProfileStatus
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
from app.schemas.phase2_state import (
    CandidateDocumentCreate,
    CandidatePlaceholderCreate,
    CandidateRankSnapshotCreate,
    FileProcessingJobCreate,
    HiringSessionCreate,
    JobProfileConfirm,
    JobProfileDraftCreate,
    ScoringProfileCreate,
    SessionSnapshotCreate,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Phase2StateService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_hiring_session(self, payload: HiringSessionCreate) -> HiringSession:
        hiring_session = HiringSession(
            title=payload.title,
            role_slug=payload.role_slug,
            created_by=payload.created_by,
            session_metadata=payload.session_metadata,
        )
        self.session.add(hiring_session)
        self.session.commit()
        self.session.refresh(hiring_session)
        return hiring_session

    def save_job_profile_draft(self, payload: JobProfileDraftCreate) -> JobProfile:
        next_version = self._next_job_profile_version(payload.hiring_session_id)
        job_profile = JobProfile(
            hiring_session_id=payload.hiring_session_id,
            title=payload.title,
            source_type=payload.source_type,
            raw_text=payload.raw_text,
            structured_content=payload.structured_content,
            job_profile_version=next_version,
            status=JobProfileStatus.DRAFT,
            created_by=payload.created_by,
        )
        self.session.add(job_profile)
        self.session.flush()

        for requirement_payload in payload.requirements:
            self.session.add(
                JobRequirement(
                    hiring_session_id=payload.hiring_session_id,
                    job_profile_id=job_profile.id,
                    requirement_name=requirement_payload.requirement_name,
                    canonical_name=requirement_payload.canonical_name,
                    requirement_type=requirement_payload.requirement_type,
                    category=requirement_payload.category,
                    source=requirement_payload.source,
                    is_known_taxonomy_item=requirement_payload.is_known_taxonomy_item,
                    is_custom_requirement=requirement_payload.is_custom_requirement,
                    evidence_required=requirement_payload.evidence_required,
                    evidence_policy=requirement_payload.evidence_policy,
                    suggested_importance=requirement_payload.suggested_importance,
                    confirmed_importance=requirement_payload.confirmed_importance,
                    suggested_weight=requirement_payload.suggested_weight,
                    confirmed_weight=requirement_payload.confirmed_weight,
                    confidence=requirement_payload.confidence,
                )
            )

        hiring_session = self._get_hiring_session(payload.hiring_session_id)
        hiring_session.job_profile_version = next_version
        self.session.commit()
        self.session.refresh(job_profile)
        return job_profile

    def confirm_job_profile_version(self, payload: JobProfileConfirm) -> JobProfile:
        job_profile = self.session.get(JobProfile, payload.job_profile_id)
        if job_profile is None:
            raise ValueError(f"Job profile {payload.job_profile_id} does not exist.")

        prior_profiles = self.session.scalars(
            select(JobProfile).where(
                JobProfile.hiring_session_id == job_profile.hiring_session_id,
                JobProfile.id != job_profile.id,
            )
        ).all()
        for prior_profile in prior_profiles:
            if prior_profile.status != JobProfileStatus.ARCHIVED:
                prior_profile.status = JobProfileStatus.OUTDATED
                prior_profile.is_outdated = True

        job_profile.status = JobProfileStatus.CONFIRMED
        job_profile.is_outdated = False
        job_profile.confirmed_by = payload.confirmed_by
        job_profile.confirmed_at = utc_now()

        hiring_session = self._get_hiring_session(job_profile.hiring_session_id)
        hiring_session.job_profile_version = job_profile.job_profile_version

        self.session.commit()
        self.session.refresh(job_profile)
        return job_profile

    def create_candidate_document(self, payload: CandidateDocumentCreate) -> CandidateDocument:
        candidate_document = CandidateDocument(**payload.model_dump())
        self.session.add(candidate_document)
        self.session.commit()
        self.session.refresh(candidate_document)
        return candidate_document

    def create_candidate_placeholder(self, payload: CandidatePlaceholderCreate) -> CandidateProfile:
        candidate_profile = CandidateProfile(
            hiring_session_id=payload.hiring_session_id,
            candidate_document_id=payload.candidate_document_id,
            full_name=payload.full_name,
            email=payload.email,
            phone=payload.phone,
            current_title=payload.current_title,
            location=payload.location,
            summary=payload.summary,
            sensitive_profile=payload.sensitive_profile,
            structured_profile=payload.structured_profile,
            is_placeholder=True,
        )
        self.session.add(candidate_profile)
        self.session.commit()
        self.session.refresh(candidate_profile)
        return candidate_profile

    def save_session_snapshot(self, payload: SessionSnapshotCreate) -> SessionSnapshot:
        raise RuntimeError(
            "Direct session snapshot writes are not supported. "
            "Use ActionExecutor.save_session_snapshot() so the action is audit-logged."
        )

    def restore_session_snapshot(self, snapshot_id) -> SessionSnapshot:
        snapshot = self.session.get(SessionSnapshot, snapshot_id)
        if snapshot is None:
            raise ValueError(f"Session snapshot {snapshot_id} does not exist.")
        return snapshot

    def create_scoring_profile(self, payload: ScoringProfileCreate) -> ScoringProfile:
        scoring_profile_version = payload.scoring_profile_version or self._next_scoring_profile_version(payload.hiring_session_id)
        scoring_profile = ScoringProfile(
            hiring_session_id=payload.hiring_session_id,
            job_profile_id=payload.job_profile_id,
            job_profile_version=payload.job_profile_version,
            scoring_profile_version=scoring_profile_version,
            score_formula_version=payload.score_formula_version,
            total_weight=payload.total_weight,
            status=ScoringProfileStatus.DRAFT,
            created_by=payload.created_by,
            notes=payload.notes,
        )
        self.session.add(scoring_profile)
        self.session.flush()

        for item_payload in payload.items:
            self.session.add(
                ScoringProfileItem(
                    scoring_profile_id=scoring_profile.id,
                    requirement_id=item_payload.requirement_id,
                    importance_level=item_payload.importance_level,
                    weight_percent=item_payload.weight_percent,
                    max_points=item_payload.max_points,
                    evidence_policy=item_payload.evidence_policy,
                )
            )

        hiring_session = self._get_hiring_session(payload.hiring_session_id)
        hiring_session.scoring_profile_version = scoring_profile_version
        hiring_session.score_formula_version = payload.score_formula_version

        self.session.commit()
        self.session.refresh(scoring_profile)
        return scoring_profile

    def create_candidate_rank_snapshot(self, payload: CandidateRankSnapshotCreate) -> CandidateRankSnapshot:
        rank_snapshot = CandidateRankSnapshot(**payload.model_dump())
        self.session.add(rank_snapshot)
        self.session.flush()

        hiring_session = self._get_hiring_session(payload.hiring_session_id)
        hiring_session.last_rank_snapshot_id = rank_snapshot.id
        hiring_session.scoring_profile_version = payload.scoring_profile_version
        hiring_session.score_formula_version = payload.score_formula_version

        self.session.commit()
        self.session.refresh(rank_snapshot)
        return rank_snapshot

    def create_file_processing_job(self, payload: FileProcessingJobCreate) -> FileProcessingJob:
        file_processing_job = FileProcessingJob(**payload.model_dump())
        self.session.add(file_processing_job)
        self.session.commit()
        self.session.refresh(file_processing_job)
        return file_processing_job

    def _next_job_profile_version(self, hiring_session_id) -> int:
        result = self.session.scalar(
            select(func.max(JobProfile.job_profile_version)).where(JobProfile.hiring_session_id == hiring_session_id)
        )
        return int(result or 0) + 1

    def _next_scoring_profile_version(self, hiring_session_id) -> int:
        result = self.session.scalar(
            select(func.max(ScoringProfile.scoring_profile_version)).where(
                ScoringProfile.hiring_session_id == hiring_session_id
            )
        )
        return int(result or 0) + 1

    def _get_hiring_session(self, hiring_session_id) -> HiringSession:
        hiring_session = self.session.get(HiringSession, hiring_session_id)
        if hiring_session is None:
            raise ValueError(f"Hiring session {hiring_session_id} does not exist.")
        return hiring_session

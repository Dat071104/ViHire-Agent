from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
import uuid

from sqlalchemy import JSON, Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.db.base import Base
from app.models.enums import (
    CandidateBucket,
    FileProcessingStatus,
    JobProfileStatus,
    MatchStatus,
    ScoringProfileStatus,
    SessionStatus,
    WorkflowEventStatus,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def enum_values(enum_cls: type) -> list[str]:
    return [item.value for item in enum_cls]


def build_enum(enum_cls: type, name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        validate_strings=True,
        values_callable=enum_values,
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


class HiringSession(TimestampMixin, Base):
    __tablename__ = "hiring_sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    role_slug: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[SessionStatus] = mapped_column(
        build_enum(SessionStatus, "session_status"),
        default=SessionStatus.DRAFT,
        nullable=False,
    )
    job_profile_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    scoring_profile_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score_formula_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_rank_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    session_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    job_profiles: Mapped[list[JobProfile]] = relationship(back_populates="hiring_session")
    job_requirements: Mapped[list[JobRequirement]] = relationship(back_populates="hiring_session")
    scoring_profiles: Mapped[list[ScoringProfile]] = relationship(back_populates="hiring_session")
    session_custom_requirements: Mapped[list[SessionCustomRequirement]] = relationship(back_populates="hiring_session")
    requirement_change_logs: Mapped[list[RequirementChangeLog]] = relationship(back_populates="hiring_session")
    candidate_documents: Mapped[list[CandidateDocument]] = relationship(back_populates="hiring_session")
    candidate_profiles: Mapped[list[CandidateProfile]] = relationship(back_populates="hiring_session")
    candidate_buckets: Mapped[list[CandidateBucketStatus]] = relationship(back_populates="hiring_session")
    candidate_notes: Mapped[list[CandidateNote]] = relationship(back_populates="hiring_session")
    match_results: Mapped[list[MatchResult]] = relationship(back_populates="hiring_session")
    candidate_rank_snapshots: Mapped[list[CandidateRankSnapshot]] = relationship(back_populates="hiring_session")
    session_snapshots: Mapped[list[SessionSnapshot]] = relationship(back_populates="hiring_session")
    file_processing_jobs: Mapped[list[FileProcessingJob]] = relationship(back_populates="hiring_session")
    duplicate_groups: Mapped[list[DuplicateGroup]] = relationship(back_populates="hiring_session")
    workflow_events: Mapped[list[WorkflowEvent]] = relationship(back_populates="hiring_session")
    workflow_checkpoints: Mapped[list[WorkflowCheckpoint]] = relationship(back_populates="hiring_session")


class JobProfile(TimestampMixin, Base):
    __tablename__ = "job_profiles"
    __table_args__ = (
        UniqueConstraint("hiring_session_id", "job_profile_version", name="uq_job_profiles_session_version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    structured_content: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    job_profile_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[JobProfileStatus] = mapped_column(
        build_enum(JobProfileStatus, "job_profile_status"),
        default=JobProfileStatus.DRAFT,
        nullable=False,
    )
    is_outdated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confirmed_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="job_profiles")
    requirements: Mapped[list[JobRequirement]] = relationship(back_populates="job_profile")
    scoring_profiles: Mapped[list[ScoringProfile]] = relationship(back_populates="job_profile")
    candidate_rank_snapshots: Mapped[list[CandidateRankSnapshot]] = relationship(back_populates="job_profile")
    match_results: Mapped[list[MatchResult]] = relationship(back_populates="job_profile")


class JobRequirement(TimestampMixin, Base):
    __tablename__ = "job_requirements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    job_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_profiles.id"), nullable=False, index=True)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    requirement_name: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    requirement_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_known_taxonomy_item: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_custom_requirement: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    evidence_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    evidence_policy: Mapped[str | None] = mapped_column(String(255), nullable=True)
    suggested_importance: Mapped[str | None] = mapped_column(String(50), nullable=True)
    confirmed_importance: Mapped[str | None] = mapped_column(String(50), nullable=True)
    suggested_weight: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    confirmed_weight: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)

    job_profile: Mapped[JobProfile] = relationship(back_populates="requirements")
    hiring_session: Mapped[HiringSession] = relationship(back_populates="job_requirements")
    scoring_profile_items: Mapped[list[ScoringProfileItem]] = relationship(back_populates="requirement")
    change_logs: Mapped[list[RequirementChangeLog]] = relationship(back_populates="requirement")


class ScoringProfile(TimestampMixin, Base):
    __tablename__ = "scoring_profiles"
    __table_args__ = (
        UniqueConstraint("hiring_session_id", "scoring_profile_version", name="uq_scoring_profiles_session_version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    job_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_profiles.id"), nullable=False, index=True)
    job_profile_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    scoring_profile_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    score_formula_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    total_weight: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("100.00"), nullable=False)
    status: Mapped[ScoringProfileStatus] = mapped_column(
        build_enum(ScoringProfileStatus, "scoring_profile_status"),
        default=ScoringProfileStatus.DRAFT,
        nullable=False,
    )
    is_outdated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confirmed_by_hr: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="scoring_profiles")
    job_profile: Mapped[JobProfile] = relationship(back_populates="scoring_profiles")
    items: Mapped[list[ScoringProfileItem]] = relationship(back_populates="scoring_profile")
    match_results: Mapped[list[MatchResult]] = relationship(back_populates="scoring_profile")
    candidate_rank_snapshots: Mapped[list[CandidateRankSnapshot]] = relationship(back_populates="scoring_profile")
    requirement_change_logs: Mapped[list[RequirementChangeLog]] = relationship(back_populates="scoring_profile")


class ScoringProfileItem(TimestampMixin, Base):
    __tablename__ = "scoring_profile_items"
    __table_args__ = (
        UniqueConstraint("scoring_profile_id", "requirement_id", name="uq_scoring_profile_items_profile_requirement"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scoring_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scoring_profiles.id"), nullable=False, index=True)
    requirement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_requirements.id"), nullable=False, index=True)
    importance_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    weight_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    max_points: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    evidence_policy: Mapped[str | None] = mapped_column(String(255), nullable=True)

    scoring_profile: Mapped[ScoringProfile] = relationship(back_populates="items")
    requirement: Mapped[JobRequirement] = relationship(back_populates="scoring_profile_items")


class SessionCustomRequirement(TimestampMixin, Base):
    __tablename__ = "session_custom_requirements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    job_profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("job_profiles.id"), nullable=True, index=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    suggested_importance: Mapped[str | None] = mapped_column(String(50), nullable=True)
    suggested_weight: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    accepted_for_session: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="session_custom_requirements")


class RequirementAlias(TimestampMixin, Base):
    __tablename__ = "requirement_aliases"
    __table_args__ = (
        UniqueConstraint("alias", "role_scope", name="uq_requirement_aliases_alias_role_scope"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    alias: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role_scope: Mapped[str | None] = mapped_column(String(100), nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RequirementChangeLog(Base):
    __tablename__ = "requirement_change_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    job_profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("job_profiles.id"), nullable=True, index=True)
    requirement_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("job_requirements.id"), nullable=True, index=True)
    scoring_profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("scoring_profiles.id"), nullable=True, index=True)
    change_type: Mapped[str] = mapped_column(String(100), nullable=False)
    field_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    previous_value: Mapped[dict[str, Any] | list[Any] | str | None] = mapped_column(JSON, nullable=True)
    new_value: Mapped[dict[str, Any] | list[Any] | str | None] = mapped_column(JSON, nullable=True)
    changed_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="requirement_change_logs")
    requirement: Mapped[JobRequirement | None] = relationship(back_populates="change_logs")
    scoring_profile: Mapped[ScoringProfile | None] = relationship(back_populates="requirement_change_logs")


class CandidateDocument(TimestampMixin, Base):
    __tablename__ = "candidate_documents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    storage_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    upload_batch_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="candidate_documents")
    candidate_profile: Mapped[CandidateProfile | None] = relationship(back_populates="candidate_document", uselist=False)
    file_processing_jobs: Mapped[list[FileProcessingJob]] = relationship(back_populates="candidate_document")
    extraction_attempts: Mapped[list[ExtractionAttempt]] = relationship(back_populates="candidate_document")


class CandidateProfile(TimestampMixin, Base):
    __tablename__ = "candidate_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    candidate_document_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("candidate_documents.id"),
        nullable=True,
        unique=True,
    )
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    current_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    years_experience: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sensitive_profile: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    structured_profile: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    is_placeholder: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_outdated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="candidate_profiles")
    candidate_document: Mapped[CandidateDocument | None] = relationship(back_populates="candidate_profile")
    bucket_status: Mapped[CandidateBucketStatus | None] = relationship(back_populates="candidate_profile", uselist=False)
    notes: Mapped[list[CandidateNote]] = relationship(back_populates="candidate_profile")
    match_results: Mapped[list[MatchResult]] = relationship(back_populates="candidate_profile")
    file_processing_jobs: Mapped[list[FileProcessingJob]] = relationship(back_populates="candidate_profile")


class CandidateBucketStatus(TimestampMixin, Base):
    __tablename__ = "candidate_bucket_status"
    __table_args__ = (
        UniqueConstraint("hiring_session_id", "candidate_profile_id", name="uq_candidate_bucket_status_session_candidate"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    candidate_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=False, index=True)
    bucket: Mapped[CandidateBucket] = mapped_column(
        build_enum(CandidateBucket, "candidate_bucket"),
        default=CandidateBucket.PENDING,
        nullable=False,
    )
    rank_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_rank_snapshots.id"), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="candidate_buckets")
    candidate_profile: Mapped[CandidateProfile] = relationship(back_populates="bucket_status")


class CandidateNote(TimestampMixin, Base):
    __tablename__ = "candidate_notes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    candidate_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=False, index=True)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="candidate_notes")
    candidate_profile: Mapped[CandidateProfile] = relationship(back_populates="notes")


class MatchResult(TimestampMixin, Base):
    __tablename__ = "match_results"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    candidate_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=False, index=True)
    job_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("job_profiles.id"), nullable=False, index=True)
    scoring_profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("scoring_profiles.id"), nullable=True, index=True)
    job_profile_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    scoring_profile_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    score_formula_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[MatchStatus] = mapped_column(
        build_enum(MatchStatus, "match_status"),
        default=MatchStatus.PENDING,
        nullable=False,
    )
    total_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    score_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    evidence_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    is_outdated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="match_results")
    candidate_profile: Mapped[CandidateProfile] = relationship(back_populates="match_results")
    job_profile: Mapped[JobProfile] = relationship(back_populates="match_results")
    scoring_profile: Mapped[ScoringProfile | None] = relationship(back_populates="match_results")


class CandidateRankSnapshot(TimestampMixin, Base):
    __tablename__ = "candidate_rank_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    job_profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("job_profiles.id"), nullable=True, index=True)
    scoring_profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("scoring_profiles.id"), nullable=True, index=True)
    job_profile_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    scoring_profile_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    score_formula_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    ranking_mode: Mapped[str | None] = mapped_column(String(100), nullable=True)
    snapshot_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    valid_candidate_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_outdated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="candidate_rank_snapshots")
    job_profile: Mapped[JobProfile | None] = relationship(back_populates="candidate_rank_snapshots")
    scoring_profile: Mapped[ScoringProfile | None] = relationship(back_populates="candidate_rank_snapshots")
    session_snapshots: Mapped[list[SessionSnapshot]] = relationship(back_populates="rank_snapshot")


class SessionSnapshot(TimestampMixin, Base):
    __tablename__ = "session_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    rank_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_rank_snapshots.id"), nullable=True)
    snapshot_name: Mapped[str] = mapped_column(String(255), nullable=False)
    snapshot_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    job_profile_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    scoring_profile_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score_formula_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_outdated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="session_snapshots")
    rank_snapshot: Mapped[CandidateRankSnapshot | None] = relationship(back_populates="session_snapshots")


class FileProcessingJob(TimestampMixin, Base):
    __tablename__ = "file_processing_jobs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    candidate_document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_documents.id"), nullable=True, index=True)
    candidate_profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=True, index=True)
    status: Mapped[FileProcessingStatus] = mapped_column(
        build_enum(FileProcessingStatus, "file_processing_status"),
        default=FileProcessingStatus.QUEUED,
        nullable=False,
    )
    job_type: Mapped[str] = mapped_column(String(50), default="cv_upload", nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    progress_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="file_processing_jobs")
    candidate_document: Mapped[CandidateDocument | None] = relationship(back_populates="file_processing_jobs")
    candidate_profile: Mapped[CandidateProfile | None] = relationship(back_populates="file_processing_jobs")
    steps: Mapped[list[FileProcessingStep]] = relationship(back_populates="file_processing_job")
    extraction_attempts: Mapped[list[ExtractionAttempt]] = relationship(back_populates="file_processing_job")


class FileProcessingStep(TimestampMixin, Base):
    __tablename__ = "file_processing_steps"
    __table_args__ = (
        UniqueConstraint("file_processing_job_id", "sequence_number", name="uq_file_processing_steps_job_sequence"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    file_processing_job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("file_processing_jobs.id"), nullable=False, index=True)
    step_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[FileProcessingStatus] = mapped_column(
        build_enum(FileProcessingStatus, "file_processing_step_status"),
        default=FileProcessingStatus.QUEUED,
        nullable=False,
    )
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    detail_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    file_processing_job: Mapped[FileProcessingJob] = relationship(back_populates="steps")


class ExtractionAttempt(TimestampMixin, Base):
    __tablename__ = "extraction_attempts"
    __table_args__ = (
        UniqueConstraint("file_processing_job_id", "attempt_number", name="uq_extraction_attempts_job_attempt"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    file_processing_job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("file_processing_jobs.id"), nullable=False, index=True)
    candidate_document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_documents.id"), nullable=True, index=True)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    extractor_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[FileProcessingStatus] = mapped_column(
        build_enum(FileProcessingStatus, "extraction_attempt_status"),
        default=FileProcessingStatus.EXTRACTING,
        nullable=False,
    )
    raw_response_ref: Mapped[str | None] = mapped_column(String(500), nullable=True)
    extracted_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)

    file_processing_job: Mapped[FileProcessingJob] = relationship(back_populates="extraction_attempts")
    candidate_document: Mapped[CandidateDocument | None] = relationship(back_populates="extraction_attempts")


class DuplicateGroup(TimestampMixin, Base):
    __tablename__ = "duplicate_groups"
    __table_args__ = (
        UniqueConstraint("hiring_session_id", "group_key", name="uq_duplicate_groups_session_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    group_key: Mapped[str] = mapped_column(String(255), nullable=False)
    resolution_status: Mapped[str | None] = mapped_column(String(100), nullable=True)
    canonical_candidate_profile_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=True)
    member_candidate_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="duplicate_groups")


class WorkflowEvent(Base):
    __tablename__ = "workflow_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    workflow_name: Mapped[str] = mapped_column(String(100), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[WorkflowEventStatus] = mapped_column(
        build_enum(WorkflowEventStatus, "workflow_event_status"),
        default=WorkflowEventStatus.PENDING,
        nullable=False,
    )
    rank_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_rank_snapshots.id"), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="workflow_events")


class WorkflowCheckpoint(TimestampMixin, Base):
    __tablename__ = "workflow_checkpoints"
    __table_args__ = (
        UniqueConstraint("hiring_session_id", "workflow_name", "checkpoint_key", name="uq_workflow_checkpoints_scope"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    hiring_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_sessions.id"), nullable=False, index=True)
    workflow_name: Mapped[str] = mapped_column(String(100), nullable=False)
    checkpoint_key: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[WorkflowEventStatus] = mapped_column(
        build_enum(WorkflowEventStatus, "workflow_checkpoint_status"),
        default=WorkflowEventStatus.PENDING,
        nullable=False,
    )
    rank_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_rank_snapshots.id"), nullable=True)
    state_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    resume_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_outdated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    hiring_session: Mapped[HiringSession] = relationship(back_populates="workflow_checkpoints")

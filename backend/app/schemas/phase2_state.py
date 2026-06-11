from __future__ import annotations

from decimal import Decimal
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import FileProcessingStatus


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HiringSessionCreate(StrictSchema):
    title: str
    role_slug: str | None = None
    created_by: str | None = None
    session_metadata: dict[str, Any] = Field(default_factory=dict)


class JobRequirementDraftCreate(StrictSchema):
    requirement_name: str
    canonical_name: str | None = None
    requirement_type: str | None = None
    category: str | None = None
    source: str | None = None
    is_known_taxonomy_item: bool = False
    is_custom_requirement: bool = False
    evidence_required: bool = True
    evidence_policy: str | None = None
    suggested_importance: str | None = None
    confirmed_importance: str | None = None
    suggested_weight: Decimal | None = None
    confirmed_weight: Decimal | None = None
    confidence: Decimal | None = None


class JobProfileDraftCreate(StrictSchema):
    hiring_session_id: uuid.UUID
    title: str
    source_type: str = "manual"
    raw_text: str | None = None
    structured_content: dict[str, Any] = Field(default_factory=dict)
    created_by: str | None = None
    requirements: list[JobRequirementDraftCreate] = Field(default_factory=list)


class JobProfileConfirm(StrictSchema):
    job_profile_id: uuid.UUID
    confirmed_by: str | None = None


class CandidateDocumentCreate(StrictSchema):
    hiring_session_id: uuid.UUID
    file_name: str
    file_type: str | None = None
    storage_path: str | None = None
    checksum: str | None = None
    upload_batch_id: str | None = None
    source_label: str | None = None
    is_primary: bool = True


class CandidatePlaceholderCreate(StrictSchema):
    hiring_session_id: uuid.UUID
    candidate_document_id: uuid.UUID | None = None
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    current_title: str | None = None
    location: str | None = None
    summary: str | None = None
    sensitive_profile: dict[str, Any] = Field(default_factory=dict)
    structured_profile: dict[str, Any] = Field(default_factory=dict)


class SessionSnapshotCreate(StrictSchema):
    hiring_session_id: uuid.UUID
    snapshot_name: str
    snapshot_payload: dict[str, Any] = Field(default_factory=dict)
    rank_snapshot_id: uuid.UUID | None = None
    job_profile_version: int = 0
    scoring_profile_version: int = 0
    score_formula_version: int = 0
    created_by: str | None = None


class ScoringProfileItemCreate(StrictSchema):
    requirement_id: uuid.UUID
    importance_level: str | None = None
    weight_percent: Decimal = Decimal("0.00")
    max_points: Decimal | None = None
    evidence_policy: str | None = None


class ScoringProfileCreate(StrictSchema):
    hiring_session_id: uuid.UUID
    job_profile_id: uuid.UUID
    job_profile_version: int
    scoring_profile_version: int | None = None
    score_formula_version: int = 1
    total_weight: Decimal = Decimal("100.00")
    created_by: str | None = None
    notes: str | None = None
    items: list[ScoringProfileItemCreate] = Field(default_factory=list)


class CandidateRankSnapshotCreate(StrictSchema):
    hiring_session_id: uuid.UUID
    job_profile_id: uuid.UUID | None = None
    scoring_profile_id: uuid.UUID | None = None
    job_profile_version: int = 1
    scoring_profile_version: int = 1
    score_formula_version: int = 1
    ranking_mode: str | None = None
    snapshot_payload: dict[str, Any] = Field(default_factory=dict)
    valid_candidate_count: int = 0
    created_by: str | None = None


class FileProcessingJobCreate(StrictSchema):
    hiring_session_id: uuid.UUID
    candidate_document_id: uuid.UUID | None = None
    candidate_profile_id: uuid.UUID | None = None
    status: FileProcessingStatus = FileProcessingStatus.QUEUED
    job_type: str = "cv_upload"
    attempt_count: int = 0
    error_code: str | None = None
    error_detail: str | None = None
    progress_payload: dict[str, Any] = Field(default_factory=dict)

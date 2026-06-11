from enum import StrEnum


class SessionStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class JobProfileStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    OUTDATED = "outdated"
    ARCHIVED = "archived"


class CandidateBucket(StrEnum):
    PENDING = "pending"
    CONSIDER = "consider"
    PASS = "pass"
    NOT_PASS = "not_pass"
    INTERVIEW = "interview"
    NEEDS_REVIEW = "needs_review"
    FAILED_PARSE = "failed_parse"


class FileProcessingStatus(StrEnum):
    QUEUED = "queued"
    READING_PDF = "reading_pdf"
    PARSED = "parsed"
    EXTRACTING = "extracting"
    VALIDATING = "validating"
    MATCHING = "matching"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"
    FAILED_PARSE = "failed_parse"
    FAILED_EXTRACTION = "failed_extraction"
    DUPLICATE_DETECTED = "duplicate_detected"
    TIMEOUT = "timeout"


class MatchStatus(StrEnum):
    UNAVAILABLE = "unavailable"
    PENDING = "pending"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"
    OUTDATED = "outdated"
    FAILED = "failed"


class WorkflowEventStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class ScoringProfileStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    STALE = "stale"
    ARCHIVED = "archived"


class ActionStatus(StrEnum):
    PREVIEWED = "previewed"
    CONFIRMED = "confirmed"
    EXECUTED = "executed"
    PARTIALLY_FAILED = "partially_failed"
    FAILED = "failed"
    UNDONE = "undone"
    CANCELLED = "cancelled"


class ActionActor(StrEnum):
    HR_USER = "hr_user"
    AI_ASSISTANT = "ai_assistant"
    SYSTEM = "system"


class ActionType(StrEnum):
    MOVE_CANDIDATE_TO_BUCKET = "move_candidate_to_bucket"
    BULK_MOVE_CANDIDATES = "bulk_move_candidates"
    ADD_CANDIDATE_NOTE = "add_candidate_note"
    SAVE_SESSION_SNAPSHOT = "save_session_snapshot"

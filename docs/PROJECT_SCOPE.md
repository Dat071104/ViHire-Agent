# ViHire-Agent Project Scope

## Purpose

ViHire-Agent is a controlled HR decision-support product for Vietnamese IT recruitment teams. It helps HR turn intake and JD content into a structured hiring workflow with evidence-based candidate review, but it does not make hiring decisions on its own.

## Product Contract

- HR is the final decision maker for scoring-profile confirmation, candidate movement, shortlist decisions, and any external communication.
- Chat captures intent; UI controls execution.
- AI may suggest actions and drafts, but risky actions must be previewed, confirmed, audit-logged, and undoable where possible.
- PostgreSQL is the future source of truth for business state.
- LangGraph may be introduced later as orchestration only and must not replace persisted business state.

## In Scope For The Product

- HR intake and session creation.
- Editable JD creation and JD versioning.
- JD Requirement Calibration that produces a session/JD-level scoring profile draft for HR confirmation.
- Candidate CV processing with per-file isolation and partial-failure visibility.
- Deterministic fit scoring with evidence requirements.
- Separate candidate fit analysis and multi-candidate ranking modes.
- Controlled AI actions, drafts, audit logs, undo, and end-session checklist flows.

## Supported MVP Role Focus

Optimized role families:

- Business Analyst
- Data Analyst
- AI Engineer

Unsupported roles must fall back to Manual JD Mode. They must not block the session, crash the workflow, or silently apply unsupported role assumptions.

## Explicit Non-Goals For Phase 0 And Phase 1

- No upload pipeline implementation yet.
- No parser, extraction, matching, scoring, or ranking logic yet.
- No AI command execution yet.
- No LangGraph workflow implementation yet.
- No production database schema for product features yet.
- No real CVs, private data, secrets, datasets, model files, or generated artifacts.

## Scoring And Ranking Contract

- JD import must not modify global scoring or global taxonomy.
- AI may only suggest a session/JD-level scoring profile.
- HR must confirm the scoring profile before matching can use it.
- Matching must later use HR-confirmed scoring profiles only.
- Candidate fit score and relative ranking are separate concepts.
- Unknown JD requirements must not be silently ignored.
- Soft-skill scoring must stay limited and guarded because evidence is weaker and bias risk is higher.
- Sensitive fields may be extracted for display or contact workflows where appropriate, but they must never affect scoring.

## Degraded Mode Expectations

- `0 valid CV`: show manual review / failed-files handling, not fake ranking.
- `1 valid CV`: show Candidate Fit Analysis, not `Rank #1/1`.
- `2-3 valid CVs`: show Small Batch Ranking.
- `4-20 valid CVs`: show Full Ranking Dashboard.
- Partial failures must remain visible and must not block valid candidates from being reviewed.

## Future Stability Gate

Before scaling beyond small-batch confidence, the product must pass a Small Batch MVP Stability Gate covering 1-CV mode, 3-CV mode, bucket moves, undo, refresh persistence, and end-session checklist behavior.

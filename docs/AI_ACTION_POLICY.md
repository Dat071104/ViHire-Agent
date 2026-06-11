# ViHire-Agent AI Action Policy

## Principle

AI is an assistant that proposes and helps execute controlled workflow actions. It is not allowed to operate as an autonomous recruiter.

## Core Rules

- Chat captures intent; UI controls execution.
- Every risky AI action must be whitelisted.
- Every risky AI action must show a preview before execution.
- Human confirmation is required before execution.
- Every executed risky action must be audit-logged.
- Undo support is required where the action is practically reversible.
- Failed or uncertain AI work must be shown to HR and must never be hidden.

## Allowed Action Categories

AI may later support only approved workflow actions such as:

- suggest JD improvements or clarifications;
- suggest a session/JD-level scoring profile draft;
- move candidates between internal workflow buckets after preview and confirmation;
- add or summarize notes;
- draft internal handoff text or candidate communication drafts;
- compare candidates or summarize evidence;
- surface unresolved checklist items;
- prepare shortlist/export suggestions after confirmation.

Allowance in this policy does not mean the feature is implemented in Phase 1. It only defines future safety boundaries.

## Required Execution Controls

For any non-trivial or state-changing AI action:

1. Resolve the scope and affected records.
2. Show preview of the exact proposed change.
3. Require explicit HR confirmation.
4. Execute through the same backend action path the UI uses.
5. Write an audit log with actor, time, targets, action type, preview payload, result, and failure details.
6. Provide undo when the operation is reversible.
7. Report partial-failure results without masking them.

## Forbidden AI Actions

AI must never:

- send real emails;
- permanently delete candidates or candidate data;
- auto-reject candidates;
- directly modify fit scores or ranking outcomes;
- scrape LinkedIn;
- contact Zalo or other external messaging channels;
- use sensitive attributes for scoring;
- hide failed, uncertain, or partial-failure work;
- mutate global scoring from a JD import;
- silently ignore unknown JD requirements.

## Scoring Profile Guardrails

- AI may only suggest a session/JD-level scoring profile.
- JD import must not modify global scoring.
- Unknown requirements must become custom requirements, ambiguity prompts, or explicit ignore decisions.
- Soft-skill suggestions must respect caps/warnings.
- Matching must later use confirmed scoring profiles only, not unconfirmed AI suggestions.

## Language And UX Guardrails

- Use wording that preserves HR ownership, such as `Review`, `Confirm`, `Move`, `Draft`, and `Not Pass`.
- Avoid wording that implies the AI made a final hiring decision.

# ViHire-Agent Safety And Privacy

## Safety Position

ViHire-Agent handles recruitment data and recommendations, so safety and privacy are first-class product requirements. The system must preserve human oversight, minimize unnecessary exposure of personal data, and keep auditability for risky actions.

## Human Control

- HR remains the final decision maker.
- AI suggestions are advisory until confirmed by HR.
- Chat captures intent; UI controls execution.
- Failed or uncertain system work must remain visible.

## Sensitive Data Handling

Sensitive or protected personal attributes may appear in CVs and should be treated as non-scoring data. These fields may be extracted only when there is a valid display, contact, or compliance reason, and they must never affect matching or ranking.

Examples include:

- age or date of birth;
- gender;
- marital status;
- ethnicity or nationality when sensitive in context;
- religion;
- home address;
- personal photo;
- disability or health information;
- other protected or bias-prone attributes.

## Scoring Exclusions

- Sensitive fields must never affect fit score or candidate rank.
- AI must not infer protected traits and convert them into scoring signals.
- Soft-skill evidence must remain capped and warned because it is weaker and more bias-prone than technical/project evidence.

## Logging And Audit

- Audit logs should record operational facts needed for traceability.
- Logs should avoid storing unnecessary sensitive content.
- Errors, partial failures, and low-confidence outcomes must remain visible to HR.

## External Communication Restrictions

The product must not autonomously contact candidates or third parties.

Forbidden examples:

- sending real emails;
- messaging Zalo or other external channels;
- scraping LinkedIn or similar sources.

Only draft generation is allowed as a future capability, and draft execution must still remain under HR control outside Phase 1.

## Demo And Repository Hygiene

- Public or demo flows must use synthetic data only.
- Do not commit real CVs, private chat logs, secrets, databases, generated artifacts, or model outputs.
- Do not include production credentials in examples or configuration templates.

## Degraded And Uncertain States

- Unsupported roles must fall back to Manual JD Mode.
- Unknown JD requirements must be shown explicitly, not hidden.
- Failed file processing must remain visible and isolated from successful candidates.
- Low-confidence extraction or scoring inputs must produce warnings or review states, not silent acceptance.

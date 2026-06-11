# ViHire-Agent Roadmap

## Roadmap Principle

Build durable workflow state and policy first, then add product behavior in controlled layers. Do not skip straight into autonomous-seeming AI features.

## Milestone Sequence

| Milestone | Focus | Output |
| --- | --- | --- |
| 0 | Product contract and machine-readable policy | Scope, safety, UX, roadmap, policy configs |
| 1 | Repo skeleton | FastAPI skeleton, React/Vite skeleton, Docker Compose, PostgreSQL, Alembic init |
| 2 | State foundation | Core DB-backed workflow entities and durable session state |
| 3 | JD intake and calibration | JD builder, requirement calibration, HR-confirmed scoring profile |
| 4 | Upload and extraction baseline | Per-file jobs, parser baseline, extraction validation, partial-failure handling |
| 5 | Matching and evidence | Deterministic scoring using confirmed scoring profile and evidence rules |
| 6 | Ranking and workspace | Candidate fit analysis, ranking modes, buckets, notes, history |
| 7 | Controlled AI actions | Preview, confirmation, audit log, undo, drafts, checklist |
| Gate A | Small Batch MVP Stability Gate | Proven 1-CV and 3-CV reliability before broader complexity |
| 8 | Orchestration, regression, advanced tracks | LangGraph later, regression depth, fine-tuning later, public synthetic demo |

## Current Phase Boundary

Phase 0 and Phase 1 stop before product feature implementation.

Phase 0 covers:

- product scope;
- AI action policy;
- safety and privacy rules;
- UX principles;
- roadmap;
- machine-readable configs.

Phase 1 covers:

- backend skeleton;
- frontend skeleton;
- infrastructure skeleton;
- minimal validation setup.

## Non-Negotiable Build Order

- Build state before AI.
- Build JD requirement calibration before upload/matching logic.
- Build fit score and evidence rules before ranking UX.
- Build action log and undo before AI command execution.
- Keep PostgreSQL as source of truth.
- Keep LangGraph out of Phase 1 implementation.

## Small Batch MVP Stability Gate

Document and preserve this future gate:

- 1 valid CV must support Candidate Fit Analysis.
- 3 valid CVs must support Small Batch Ranking.
- Bucket moves must be undoable.
- Refresh must preserve state.
- Partial failures must remain visible.
- End-session checklist must expose unresolved work.

## Advanced Work Deferred

These are intentionally deferred beyond Phase 1:

- upload pipeline implementation;
- parser/extraction implementation;
- deterministic matching logic;
- ranking implementation;
- AI action executor;
- LangGraph orchestration;
- fine-tuning and public demo packaging.

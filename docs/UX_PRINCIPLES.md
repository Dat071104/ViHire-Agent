# ViHire-Agent UX Principles

## Primary UX Model

The product is a guided HR workflow, not an open-ended chatbot interface.

- Chat captures intent.
- UI controls execution.
- The UI must make state, risk, confirmation, and uncertainty visible.

## Human Trust Principles

- Preserve HR as the final decision maker.
- Prefer explicit previews over hidden automation.
- Show why a score, rank, or warning exists.
- Keep failed or uncertain work visible.
- Make undo and history easy to find for risky actions.

## JD And Scoring Profile UX

- JD import or generation must lead to an editable review step, not automatic scoring.
- AI may suggest a session/JD-level scoring profile only.
- HR confirms scoring profiles before matching.
- Unknown requirements must be surfaced as custom requirements, ambiguity prompts, or explicit ignore choices.
- Soft-skill weight above the allowed cap must show warning/confirmation.

## Ranking And Batch UX

- `0 valid CV`: show Issues or Manual Review mode.
- `1 valid CV`: show Candidate Fit Analysis only.
- `2-3 valid CVs`: show Small Batch Ranking.
- `4-20 valid CVs`: show Full Ranking Dashboard.
- Partial failures must stay visible beside successful results.
- Do not imply ranking quality when the candidate count or data quality does not support it.

## AI Action UX

- Every risky AI action needs preview and confirmation.
- AI actions should clearly list affected candidates or records.
- Bulk actions must show partial-failure details.
- Undo should be offered where possible after completion.

## Copy And Interaction Guardrails

- Avoid language that suggests autonomous rejection or final hiring decisions.
- Prefer controlled labels such as `Pass`, `Consider`, `Not Pass`, `Needs Review`, and `Draft Ready`.
- If data is stale because JD or scoring profile changed, show a stale warning and re-run path.

## Future Stability Gate

The future Small Batch MVP Stability Gate should verify that the UX remains trustworthy for:

- 1 valid CV;
- 3 valid CVs;
- refresh persistence;
- bucket move plus undo;
- partial-failure visibility;
- end-session checklist visibility.

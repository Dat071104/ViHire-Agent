# Security Policy

## Scope

ViHire-Agent is an early-stage HR workflow product. It is not production-ready and must be treated as a controlled development project.

## Sensitive Data Rules

- Do not commit real candidate CVs, PII, credentials, or secrets.
- Do not log private note content or raw CV payloads in action logs.
- Keep environment-specific secrets out of source control.

## Reporting

If you find a security or privacy issue, report it privately to the repository owner before opening a public issue.

Please include:

- affected file or component
- reproduction steps
- expected vs actual behavior
- potential impact

## Current Priority Areas

- audit-log privacy and redaction
- action execution boundaries
- undo safety for state-changing actions
- PostgreSQL migration compatibility
- secret and PII handling

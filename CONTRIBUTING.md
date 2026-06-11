# Contributing

Thanks for contributing to ViHire-Agent.

## Current Project Stage

This project is still in an early controlled-build phase. Please keep changes aligned with the current repository boundaries:

- Preserve privacy-aware logging and auditability guarantees.
- Do not add real candidate data or secrets to the repository.
- Do not bypass action logging for state-changing backend flows.
- Keep Phase 4+ features behind explicit product and safety decisions.

## Development Basics

Backend:

```powershell
cd backend
python -m pytest
```

Frontend:

```powershell
cd frontend
npm install
npm run build
```

Docker:

```powershell
docker compose config
docker compose up -d postgres
```

## Pull Request Expectations

- Keep changes scoped and explain the intent clearly.
- Add or update tests for behavior changes.
- Avoid logging sensitive content such as note bodies, emails, phones, raw CV text, or secrets.
- Document any migration or environment impact.

## Commit Style

Prefer concise conventional-style messages, for example:

- `fix: close phase 3 action log privacy gaps`
- `feat: add hr gate review shell`
- `docs: clarify audit and privacy boundaries`

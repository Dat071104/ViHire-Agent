# ViHire-Agent

ViHire-Agent is being built as a controlled HR decision-support product for Vietnamese IT recruitment workflows.

## Repository Description

ViHire-Agent is a Vietnamese IT recruitment copilot focused on controlled HR workflows, auditability, privacy-aware action logging, and human-in-the-loop candidate review.

## License

This project is released under the MIT License. See [LICENSE](LICENSE).

This repository currently includes:

- Phase 0 product contract docs and machine-readable policy configs
- Phase 1 backend/frontend/infrastructure skeleton
- Phase 2 DB foundation with SQLAlchemy models, Alembic migration, and persistence tests
- Phase 3 action-log and undo substrate with a shared backend action executor

Product features such as upload processing, matching, ranking, AI action execution, and LangGraph orchestration are intentionally not implemented yet.

## Structure

- `docs/`: product contract documents
- `configs/`: machine-readable policy configuration
- `backend/`: FastAPI skeleton, health endpoint, placeholder module boundaries, pytest smoke test, Alembic scaffold
- `frontend/`: React + TypeScript + Vite-compatible skeleton UI shell
- `docker-compose.yml`: backend, frontend, and PostgreSQL development stack

## Backend

```powershell
cd backend
python -m pytest
uvicorn app.main:app --reload
```

Health endpoint:

- `GET http://localhost:8000/health`

## Frontend

```powershell
cd frontend
npm install
npm run lint
npm run build
npm run dev
```

Default dev URL:

- `http://localhost:5173`

## Docker Compose

```powershell
docker compose up --build
```

This starts:

- backend on port `8000`
- frontend on port `5173`
- PostgreSQL on port `5432`

## Environment

Copy values from `.env.example` into your local environment or a private `.env` file before running containers outside this skeleton stage.

## Current Limits

- No Phase 4 HR Gate or later workflow/UI implementation
- No real candidate data
- No upload/parser/matching/ranking implementation
- No AI command parser, preview/confirm UI, drafts, checklist, or LangGraph integration
- No LangGraph integration

## Suggested GitHub Metadata

- Repository name: `ViHire-Agent`
- Short description: `Vietnamese IT recruitment copilot with privacy-aware audit logs, undoable HR actions, and PostgreSQL-backed workflow state.`
- Topics: `fastapi`, `react`, `postgresql`, `alembic`, `sqlalchemy`, `hr-tech`, `recruitment`, `audit-log`, `privacy`, `vite`

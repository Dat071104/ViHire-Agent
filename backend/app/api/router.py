from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.modules.actions.router import router as actions_router
from app.modules.audit.router import router as audit_router
from app.modules.candidates.router import router as candidates_router
from app.modules.jd.router import router as jd_router
from app.modules.ranking.router import router as ranking_router
from app.modules.scoring_profiles.router import router as scoring_profiles_router
from app.modules.sessions.router import router as sessions_router
from app.modules.uploads.router import router as uploads_router
from app.modules.workflow_events.router import router as workflow_events_router


api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(sessions_router)
api_router.include_router(jd_router)
api_router.include_router(candidates_router)
api_router.include_router(actions_router)
api_router.include_router(audit_router)
api_router.include_router(scoring_profiles_router)
api_router.include_router(uploads_router)
api_router.include_router(ranking_router)
api_router.include_router(workflow_events_router)

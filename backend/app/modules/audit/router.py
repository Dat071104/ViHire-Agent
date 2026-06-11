from fastapi import APIRouter


router = APIRouter(prefix="/audit", tags=["audit"])

# TODO: Add audit-log read APIs after durable state foundations exist.

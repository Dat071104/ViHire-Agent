from fastapi import APIRouter


router = APIRouter(prefix="/uploads", tags=["uploads"])

# TODO: Add per-file upload job APIs in later phases.

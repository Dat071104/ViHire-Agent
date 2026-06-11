from fastapi import APIRouter


router = APIRouter(prefix="/actions", tags=["actions"])

# TODO: Add controlled action preview/confirm endpoints in a later phase.

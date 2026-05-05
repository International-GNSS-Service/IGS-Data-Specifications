from fastapi import APIRouter
from . import v1

router = APIRouter(prefix="/station-metadata")
router.include_router(v1.router)

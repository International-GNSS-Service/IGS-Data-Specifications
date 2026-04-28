from fastapi import APIRouter
from . import v1

router = APIRouter(prefix="/raw-observations")
router.include_router(v1.router)

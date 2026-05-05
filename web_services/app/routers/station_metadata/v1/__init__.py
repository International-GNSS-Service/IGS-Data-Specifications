from fastapi import APIRouter
from . import stations

router = APIRouter()
router.include_router(stations.router)

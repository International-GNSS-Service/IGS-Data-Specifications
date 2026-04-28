from fastapi import APIRouter
from . import query, availability

router = APIRouter()
router.include_router(query.router)
router.include_router(availability.router)

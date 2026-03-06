from fastapi import APIRouter, Query

router = APIRouter(prefix="/stations", tags=["stations"])


@router.get("")
def get_stations(format: str = Query("json", enum=["json", "ascii", "geodesyml"])):
    """Get stations."""

from fastapi import APIRouter, Query

router = APIRouter(tags=["stations"])


@router.get("/v1")
def get_stations(format: str = Query("json", enum=["json", "ascii", "geodesyml"])):
    """Get stations."""

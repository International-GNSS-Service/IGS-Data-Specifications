from fastapi import APIRouter, Query

router = APIRouter(tags=["station_metadata"])


@router.get("/v1")
def get_stations(format: str = Query("json", enum=["json", "ascii", "geodesyml"])):
    """Get stations."""

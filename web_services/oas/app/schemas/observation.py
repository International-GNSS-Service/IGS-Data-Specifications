from pydantic import BaseModel
from typing import List, Optional


class Observation(BaseModel):
    phase: Optional[float]
    code: Optional[float]
    doppler: Optional[float]
    snr: Optional[float]
    constellation: Optional[str]
    satellite: Optional[int]


class ObservationsResponse(BaseModel):
    station_id: str
    start_datetime: str
    end_datetime: str
    properties: List[str]
    observations: List[Observation]

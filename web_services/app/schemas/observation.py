from pydantic import BaseModel
from typing import List, Optional


class Observation(BaseModel):
    phase_cyc: Optional[float]
    pseudorange_m: Optional[float]
    doppler_hz: Optional[float]
    cn0_dbhz: Optional[float]
    constellation: Optional[str]
    satellite: Optional[int]


class ObservationsResponse(BaseModel):
    station_id: str
    start_datetime: str
    end_datetime: str
    properties: List[str]
    observations: List[Observation]

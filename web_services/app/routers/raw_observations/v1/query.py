from datetime import datetime
from enum import Enum
from typing import Annotated, List, Optional

from app.schemas.observation import ObservationsResponse
from fastapi import APIRouter, Query
from pydantic import StringConstraints


class Constellation(str, Enum):
    GPS = "G"
    GLO = "R"
    GAL = "E"
    QZSS = "J"
    BDS = "C"
    IRNSS = "I"
    SBAS = "S"


class ObservationProperty(str, Enum):
    fcn = "fcn"
    code = "code"
    phase = "phase"
    snr = "snr"
    doppler = "doppler"
    ssi = "ssi"
    epoch_flag = "epoch_flag"
    epoch_pico = "epoch_pico"
    clock_offset = "clock_offset"
    loss_of_lock = "loss_of_lock"
    half_cycle_ambiguity = "half_cycle_ambiguity"
    boc_tracking = "boc_tracking"
    lock_time = "lock_time"


Satellite = Annotated[str, StringConstraints(min_length=3, max_length=3)]

Signal = Annotated[str, StringConstraints(min_length=2, max_length=2)]


router = APIRouter(tags=["raw_observations"])


@router.get(
    "/v1",
    summary="Get GNSS observations for a specific station",
    response_model=ObservationsResponse,
    responses={
        200: {
            "content": {
                "application/vnd.apache.arrow.stream": {},
                "application/vnd.apache.parquet": {},
                "application/vnd.igs.rinex; version=4": {},
                "application/vnd.igs.rinex; version=3": {},
                "application/vnd.igs.rinex; version=2": {},
            },
            "description": "Successful retrieval of observation data.",
        },
        400: {"description": "Bad Request."},
        404: {"description": "Station ID not found in the catalog."},
        413: {"description": "Payload Too Large."},
    },
)
def get_observations(
    station_id: str = Query(
        ..., description="9-character IGS station identifier", example="ALGO00CAN"
    ),
    session_id: str = Query(
        ...,
        description="The session identifier for this observation request",
        example="S12345",
    ),
    start_datetime: datetime = Query(
        ...,
        description="Start time of the observation period in RFC3339 formar",
        example="2024-01-01T00:00:00Z",
    ),
    end_datetime: datetime = Query(
        ...,
        description="End time of the observation period in RFC3339 format",
        example="2024-01-01T01:00:00Z",
    ),
    sampling_rate: Optional[int] = Query(
        None, description="Sample rate in seconds.", gt=0, example=30
    ),
    properties: Optional[List[ObservationProperty]] = Query(
        None,
        description="List of observation properties to include. Defaults to all except doppler.",
        examples=["code", "phase", "snr"],
    ),
    constellations: Optional[List[Constellation]] = Query(
        None,
        description="List of satellite systems to include. G=GPS, R=GLONASS, E=Galileo, "
        "J=QZSS, C=BeiDou, I=NavIC, S=SBAS.",
        examples=["G"],
    ),
    satellites: Optional[List[Satellite]] = Query(
        None,
        description="List of satellite IDs to include",
        examples=["G01"],
    ),
    signals: Optional[List[Signal]] = Query(
        None,
        description="List of observation codes to include, e.g., '1C'.",
        examples=["1C"],
    ),
):
    """Fetches a time-bounded stream of GNSS observations for a single station.
    Supports Apache Arrow streaming, Apache Parquet as well as RINEX generation via HTTP Content Negotiation (`Accept` header)."""

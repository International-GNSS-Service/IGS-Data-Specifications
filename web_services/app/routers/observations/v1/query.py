from datetime import datetime
from enum import Enum
from typing import Annotated, List, Optional

from app.schemas.observation import ObservationsResponse
from fastapi import APIRouter, Path, Query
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
    pseudorange_m = "pseudorange_m"
    phase_cyc = "phase_cyc"
    cn0_dbhz = "cn0_dbhz"
    doppler_hz = "doppler_hz"
    ssi = "ssi"
    epoch_flag = "epoch_flag"
    epoch_frac_ps = "epoch_frac_ps"
    clock_offset_s = "clock_offset_s"
    loss_of_lock = "loss_of_lock"
    half_cycle_ambiguity = "half_cycle_ambiguity"
    boc_tracking = "boc_tracking"
    lock_time_s = "lock_time_s"


Signal = Annotated[str, StringConstraints(pattern=r"^[1-9][A-Z]$")]


router = APIRouter(tags=["observations"])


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
        description="Inclusive start of the requested time window. Timezone-aware values are converted to GPST; naive values are interpreted as GPST.",
        example="2024-01-01T00:00:00",
    ),
    end_datetime: datetime = Query(
        ...,
        description="Exclusive end of the requested time window. Timezone-aware values are converted to GPST; naive values are interpreted as GPST.",
        example="2024-01-01T01:00:00",
    ),
    sampling_rate: Optional[int] = Query(
        None, description="Sample rate in seconds.", gt=0, example=30
    ),
    properties: Optional[List[ObservationProperty]] = Query(
        None,
        description="List of observation properties to include. Defaults to all except doppler_hz.",
        examples=["pseudorange_m", "phase_cyc", "cn0_dbhz"],
    ),
    constellations: Optional[List[Constellation]] = Query(
        None,
        description="List of satellite systems to include. G=GPS, R=GLONASS, E=Galileo, "
        "J=QZSS, C=BeiDou, I=NavIC, S=SBAS.",
        examples=["G"],
    ),
    satellites: Optional[List[int]] = Query(
        None,
        description="List of satellite IDs to include",
        examples=[12],
    ),
    signals: Optional[List[Signal]] = Query(
        None,
        description="List of signals to include, e.g., '1C'.",
        examples=["1C"],
    ),
):
    """Fetches a time-bounded stream of GNSS observations for a single station.
    Supports Apache Arrow streaming, Apache Parquet as well as RINEX generation via HTTP Content Negotiation (`Accept` header)."""
    # Convert timezone-aware caller bounds to naive GPST (applying offset + leap
    # seconds) and treat naive bounds directly as GPST. Filter epoch_gpst with
    # the resulting naive GPST literals rather than casting the column, so
    # partition pruning and statistics pushdown remain intact.

from fastapi import APIRouter, Query
from enum import Enum
from typing import Annotated, List, Optional
from datetime import datetime

from .query import Constellation, Signal


class Resolution(str, Enum):
    r5m = "5m"
    r1h = "1h"
    r1d = "1d"


class StationAvailabilityProperty(str, Enum):
    epoch_count = "epoch_count"
    observation_count = "observation_count"
    loss_of_lock_count = "loss_of_lock_count"
    first_epoch_gpst = "first_epoch_gpst"
    last_epoch_gpst = "last_epoch_gpst"
    tracked_constellations = "tracked_constellations"
    integrity_hash = "integrity_hash"
    satellites_per_epoch = "satellites_per_epoch"


class ConstellationAvailabilityProperty(str, Enum):
    epoch_count = "epoch_count"
    observation_count = "observation_count"
    loss_of_lock_count = "loss_of_lock_count"
    first_epoch_gpst = "first_epoch_gpst"
    last_epoch_gpst = "last_epoch_gpst"
    tracked_satellites = "tracked_satellites"
    tracked_signals = "tracked_signals"
    integrity_hash = "integrity_hash"
    satellite_epoch_count = "satellite_epoch_count"
    satellites_per_epoch = "satellites_per_epoch"


class SatelliteAvailabilityProperty(str, Enum):
    epoch_count = "epoch_count"
    observation_count = "observation_count"
    loss_of_lock_count = "loss_of_lock_count"
    first_epoch_gpst = "first_epoch_gpst"
    last_epoch_gpst = "last_epoch_gpst"
    tracked_signals = "tracked_signals"
    integrity_hash = "integrity_hash"


class SignalAvailabilityProperty(str, Enum):
    epoch_count = "epoch_count"
    observation_count = "observation_count"
    pseudorange_count = "pseudorange_count"
    phase_count = "phase_count"
    doppler_count = "doppler_count"
    cn0_count = "cn0_count"
    loss_of_lock_count = "loss_of_lock_count"
    first_epoch_gpst = "first_epoch_gpst"
    last_epoch_gpst = "last_epoch_gpst"
    tracked_satellites = "tracked_satellites"
    integrity_hash = "integrity_hash"
    cn0_dbhz = "cn0_dbhz"


class SatelliteSignalAvailabilityProperty(str, Enum):
    observation_count = "observation_count"
    pseudorange_count = "pseudorange_count"
    phase_count = "phase_count"
    doppler_count = "doppler_count"
    cn0_count = "cn0_count"
    loss_of_lock_count = "loss_of_lock_count"
    first_epoch_gpst = "first_epoch_gpst"
    last_epoch_gpst = "last_epoch_gpst"
    integrity_hash = "integrity_hash"
    cn0_dbhz = "cn0_dbhz"


# Query parameters shared by every grain.
ResolutionQuery = Annotated[
    Resolution,
    Query(
        description="Bin duration of the returned rows.",
        examples=["1d"],
    ),
]
StartQuery = Annotated[
    datetime,
    Query(
        description="Inclusive start of the query time window. Timezone-aware values are converted to GPST; naive values are interpreted as GPST.",
        examples=["2026-02-24T00:00:00"],
    ),
]
EndQuery = Annotated[
    datetime,
    Query(
        description="Exclusive end of the query time window. Timezone-aware values are converted to GPST; naive values are interpreted as GPST.",
        examples=["2026-02-25T00:00:00"],
    ),
]
StationIdQuery = Annotated[
    Optional[List[str]],
    Query(
        description="9-character IGS station identifiers. Omit to query across all stations."
    ),
]
PROPERTIES_DESCRIPTION = (
    "Columns of this grain to return. Key columns (`station_id`, `time_bin_gpst`, "
    "`bin_duration_s`, and the grain's dimensions) are always returned. When omitted, "
    "all columns are returned. Optional columns the server does not compute are null."
)

# Dimension filters, accepted only by grains that have the dimension.
ConstellationsQuery = Annotated[
    Optional[List[Constellation]],
    Query(description="Constellations to include.", examples=[["G"]]),
]
SatellitesQuery = Annotated[
    Optional[List[int]],
    Query(description="Satellites to include.", examples=[[12]]),
]
SignalsQuery = Annotated[
    Optional[List[Signal]],
    Query(description="Signals to include, e.g., '1C'.", examples=[["1C"]]),
]

RESPONSES = {
    200: {
        "content": {
            "application/vnd.apache.arrow.stream": {},
            "application/json": {},
        },
        "description": "Successful retrieval of availability rows.",
    },
    413: {"description": "Payload Too Large."},
    501: {"description": "The data center does not implement this aspect."},
}


router = APIRouter(tags=["observations"])

# For all availability endpoints below: convert timezone-aware caller bounds
# to naive GPST (applying offset + leap seconds) and treat naive bounds directly
# as GPST. Filter time_bin_gpst with the resulting naive GPST literals rather
# than casting the column, so partition pruning and statistics pushdown remain
# intact.


@router.get(
    "/v1/station-availability",
    summary="Query GNSS observation availability per station",
    responses=RESPONSES,
)
async def get_station_availability(
    resolution: ResolutionQuery,
    start_datetime: StartQuery,
    end_datetime: EndQuery,
    station_id: StationIdQuery = None,
    properties: Annotated[
        Optional[List[StationAvailabilityProperty]],
        Query(description=PROPERTIES_DESCRIPTION),
    ] = None,
):
    """Fetches station-grain availability rows at a specified bin duration.
    Used for network-wide data discovery and as the root of data center synchronization."""


@router.get(
    "/v1/constellation-availability",
    summary="Query GNSS observation availability per constellation",
    responses=RESPONSES,
)
async def get_constellation_availability(
    resolution: ResolutionQuery,
    start_datetime: StartQuery,
    end_datetime: EndQuery,
    station_id: StationIdQuery = None,
    constellations: ConstellationsQuery = None,
    properties: Annotated[
        Optional[List[ConstellationAvailabilityProperty]],
        Query(description=PROPERTIES_DESCRIPTION),
    ] = None,
):
    """Fetches constellation-grain availability rows at a specified bin duration."""


@router.get(
    "/v1/satellite-availability",
    summary="Query GNSS observation availability per satellite",
    responses=RESPONSES,
)
async def get_satellite_availability(
    resolution: ResolutionQuery,
    start_datetime: StartQuery,
    end_datetime: EndQuery,
    station_id: StationIdQuery = None,
    constellations: ConstellationsQuery = None,
    satellites: SatellitesQuery = None,
    properties: Annotated[
        Optional[List[SatelliteAvailabilityProperty]],
        Query(description=PROPERTIES_DESCRIPTION),
    ] = None,
):
    """Fetches satellite-grain availability rows at a specified bin duration."""


@router.get(
    "/v1/signal-availability",
    summary="Query GNSS observation availability per signal",
    responses=RESPONSES,
)
async def get_signal_availability(
    resolution: ResolutionQuery,
    start_datetime: StartQuery,
    end_datetime: EndQuery,
    station_id: StationIdQuery = None,
    constellations: ConstellationsQuery = None,
    signals: SignalsQuery = None,
    properties: Annotated[
        Optional[List[SignalAvailabilityProperty]],
        Query(description=PROPERTIES_DESCRIPTION),
    ] = None,
):
    """Fetches signal-grain availability rows at a specified bin duration."""


@router.get(
    "/v1/satellite-signal-availability",
    summary="Query GNSS observation availability per satellite signal",
    responses=RESPONSES,
)
async def get_satellite_signal_availability(
    resolution: ResolutionQuery,
    start_datetime: StartQuery,
    end_datetime: EndQuery,
    station_id: StationIdQuery = None,
    constellations: ConstellationsQuery = None,
    satellites: SatellitesQuery = None,
    signals: SignalsQuery = None,
    properties: Annotated[
        Optional[List[SatelliteSignalAvailabilityProperty]],
        Query(description=PROPERTIES_DESCRIPTION),
    ] = None,
):
    """Fetches satellite-signal-grain availability rows at a specified bin duration.
    The finest grain; servers may require `station_id`."""

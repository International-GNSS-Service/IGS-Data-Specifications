from fastapi import APIRouter, Query
from enum import Enum
from typing import List, Optional
from datetime import datetime
from textwrap import dedent


class Resolution(str, Enum):
    r5m = "5m"
    r1h = "1h"
    r1d = "1d"
    r1mo = "1mo"


class AvailabilityProperty(str, Enum):
    epoch_count = "epoch_count"
    expected_epoch_count = "expected_epoch_count"
    obs_count = "obs_count"
    slip_count = "slip_count"
    constellations = "constellations"
    integrity_hash = "integrity_hash"
    # Constellation shortcuts return all fields in a specific constellation struct
    g = "g"
    r = "r"
    e = "e"
    c = "c"
    j = "j"
    i = "i"
    s = "s"
    # Specific fields GPS
    g_obs_count = "g.obs_count"
    g_slip_count = "g.slip_count"
    g_satellites = "g.satellites"
    g_signals = "g.signals"
    # Specific fields GLONASS
    r_obs_count = "r.obs_count"
    r_slip_count = "r.slip_count"
    r_satellites = "r.satellites"
    r_signals = "r.signals"
    # Specific fields GALILEO
    e_obs_count = "e.obs_count"
    e_slip_count = "e.slip_count"
    e_satellites = "e.satellites"
    e_signals = "e.signals"
    # Specific fields BEIDOU
    c_obs_count = "c.obs_count"
    c_slip_count = "c.slip_count"
    c_satellites = "c.satellites"
    c_signals = "c.signals"
    # Specific fields QZSS
    j_obs_count = "j.obs_count"
    j_slip_count = "j.slip_count"
    j_satellites = "j.satellites"
    j_signals = "j.signals"
    # Specific fields SBAS
    s_obs_count = "s.obs_count"
    s_slip_count = "s.slip_count"
    s_satellites = "s.satellites"
    s_signals = "s.signals"
    # Specific fields NAVIC
    i_obs_count = "i.obs_count"
    i_slip_count = "i.slip_count"
    i_satellites = "i.satellites"
    i_signals = "i.signals"


router = APIRouter(tags=["raw_observations"])


@router.get(
    "/v1/availability",
    summary="Query GNSS observation availability",
    responses={
        200: {
            "content": {
                "application/vnd.apache.arrow.stream": {},
                "application/json": {},
            },
            "description": "Successful retrieval of availability data.",
        },
        413: {"description": "Payload Too Large."},
    },
)
async def get_observation_availability(
    resolution: Resolution = Query(
        ...,
        description="The temporal resolution of the returned availability data.",
        examples={
            "daily": {
                "summary": "Daily resolution",
                "value": "1d",
            },
            "hourly": {
                "summary": "Hourly resolution",
                "value": "1h",
            },
        },
    ),
    start_datetime: datetime = Query(
        ...,
        description="Inclusive start of the query time window (GPS Time).",
        example="2026-02-24T00:00:00Z",
    ),
    end_datetime: datetime = Query(
        ...,
        description="Exclusive end of the query time window (GPS Time).",
        example="2026-02-24T12:00:00Z",
    ),
    station_id: Optional[List[str]] = Query(
        None, description="Array of 9-character IGS station identifiers."
    ),
    properties: Optional[List[AvailabilityProperty]] = Query(
        None,
        description=dedent(
            """
            Choose which metric fields to return.

            * **Identity Dimensions:** `station_id`, `time_bin` are always returned.

            * **Root Fields:** `epoch_count`, `expected_epoch_count`, `obs_count`, `slip_count`, `constellations`, `integrity_hash`.

            * **Constellation-specific fields:**
                * Requesting a bare constellation (e.g., `g`) returns all nested fields for that constellation.
                * Use dot notation to request individual fields (e.g., `g.obs_count`).

            **Example:** `?properties=epoch_count,g.obs_count,e.satellites`
            """
        ),
    ),
):
    """Fetches a time-bounded availability index at a specified temporal resolution.
    Used for network-wide data discovery and machine-to-machine data center synchronization."""

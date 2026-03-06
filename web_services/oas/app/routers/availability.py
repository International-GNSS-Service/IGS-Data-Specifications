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
    constellation_mask = "constellation_mask"
    av_hash = "av_hash"
    # Constellation shortcuts return all fields in a specific constellation struct
    gps = "gps"
    glonass = "glonass"
    galileo = "galileo"
    beidou = "beidou"
    qzss = "qzss"
    navic = "navic"
    sbas = "sbas"
    # Specific fields
    gps_obs_count = "gps.obs_count"
    gps_slip_count = "gps.slip_count"
    gps_sat_mask = "gps.sat_mask"
    gps_signal_mask = "gps.signal_mask"
    # ... (repeat for other constellations as needed)


router = APIRouter(prefix="/availability", tags=["availability"])


@router.get(
    "/observations",
    summary="Query GNSS observation availability",
    responses={
        200: {
            "content": {
                "application/vnd.apache.arrow.stream": {},
                "application/json": {},
            },
            "description": "Successful retrieval of availability data.",
        },
        400: {"description": "Bad Request."},
        413: {"description": "Payload Too Large."},
    },
)
async def get_observation_availability(
    resolution: Resolution = Query(
        ...,
        description="The temporal resolution of the returned availability data.",
        example="1d",
    ),
    start_time: datetime = Query(
        ...,
        description="Inclusive start of the query time window (GPS Time).",
        example="2026-02-24T00:00:00Z",
    ),
    end_time: datetime = Query(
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

            * **Root Fields:** `epoch_count`, `expected_epoch_count`, `obs_count`, `slip_count`, `constellation_mask`, `av_hash`.

            * **Constellation-specific fields:**
                * Requesting a bare constellation (e.g., `gps`) returns all nested fields for that constellation.
                * Use dot notation to request individual fields (e.g., `gps.obs_count`).

            **Example:** `?fields=epoch_count,gps.obs_count,galileo.sat_mask`
            """
        ),
    ),
):
    """Fetches a time-bounded availability index at a specified temporal resolution.
    Used for network-wide data discovery and machine-to-machine data center synchronization."""

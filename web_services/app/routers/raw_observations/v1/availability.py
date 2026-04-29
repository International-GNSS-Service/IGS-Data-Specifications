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
    # Specific fields GPS
    gps_obs_count = "gps.obs_count"
    gps_slip_count = "gps.slip_count"
    gps_sat_mask = "gps.sat_mask"
    gps_signal_mask = "gps.signal_mask"
    # Specific fields GLONASS
    glonass_obs_count = "glonass.obs_count"
    glonass_slip_count = "glonass.slip_count"
    glonass_sat_mask = "glonass.sat_mask"
    glonass_signal_mask = "glonass.signal_mask"
    # Specific fields GALILEO
    galileo_obs_count = "galileo.obs_count"
    galileo_slip_count = "galileo.slip_count"
    galileo_sat_mask = "galileo.sat_mask"
    galileo_signal_mask = "galileo.signal_mask"
    # Specific fields BEIDOU
    beidou_obs_count = "beidou.obs_count"
    beidou_slip_count = "beidou.slip_count"
    beidou_sat_mask = "beidou.sat_mask"
    beidou_signal_mask = "beidou.signal_mask"
    # Specific fields QZSS
    qzss_obs_count = "qzss.obs_count"
    qzss_slip_count = "qzss.slip_count"
    qzss_sat_mask = "qzss.sat_mask"
    qzss_signal_mask = "qzss.signal_mask"
    # Specific fields SBAS
    sbas_obs_count = "sbas.obs_count"
    sbas_slip_count = "sbas.slip_count"
    sbas_sat_mask = "sbas.sat_mask"
    sbas_signal_mask = "sbas.signal_mask"
    # Specific fields NAVIC
    navic_obs_count = "navic.obs_count"
    navic_slip_count = "navic.slip_count"
    navic_sat_mask = "navic.sat_mask"
    navic_signal_mask = "navic.signal_mask"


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
        400: {"description": "Bad Request."},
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
        examples=["2026-02-24T00:00:00Z"],
        openapi_examples={"2026-02-24T00:00:00Z": {"value": "2026-02-24T00:00:00Z"}},
    ),
    end_datetime: datetime = Query(
        ...,
        description="Exclusive end of the query time window (GPS Time).",
        examples=["2026-02-24T12:00:00Z"],
        openapi_examples={"2026-02-24T12:00:00Z": {"value": "2026-02-24T12:00:00Z"}},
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

            **Example:** `?properties=epoch_count,gps.obs_count,galileo.sat_mask`
            """
        ),
    ),
):
    """Fetches a time-bounded availability index at a specified temporal resolution.
    Used for network-wide data discovery and machine-to-machine data center synchronization."""

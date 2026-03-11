from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Path, Query
from pydantic import BaseModel

router = APIRouter(prefix="/stations", tags=["stations"])


class Receiver(BaseModel):
    model: str
    serial_number: str
    firmware_version: str
    valid_from: datetime
    valid_to: Optional[datetime] = None
    elevation_cutoff_setting: Optional[int] = None
    temperature_stabilization: Optional[str] = None


class Radome(BaseModel):
    model: str
    serial_number: Optional[str]


class AntennaCable(BaseModel):
    model: str
    length: Optional[int]


class AntennaEccentricity(BaseModel):
    up: float
    north: float
    east: float


class Antenna(BaseModel):
    model: str
    radome: Radome
    serial_number: str
    valid_from: datetime
    valid_to: Optional[datetime] = None
    alignment_from_true_north: Optional[int] = None
    cable: Optional[AntennaCable]
    eccentricity: Optional[AntennaEccentricity]


class WGS84Coordinates(BaseModel):
    latitude: float
    longitude: float
    elevation: Optional[float] = None


class ITRFCoordinates(BaseModel):
    x: float
    y: float
    z: float


class GeoLocation(BaseModel):
    wgs84: WGS84Coordinates
    itrf: ITRFCoordinates


class Station(BaseModel):
    id: str
    nine_character_id: str
    domes_number: Optional[str] = None
    location: GeoLocation
    receivers: List[Receiver]
    antennas: List[Antenna]


# TODO: agency information
# TODO: meteorological sensors
# TODO: external clocks


@router.get(
    "",
    summary="Get all GNSS stations",
    response_model=List[Station],
    responses={
        200: {
            "content": {"application/json": {}},
            "description": "Successful retrieval of station metadata.",
        },
        400: {"description": "Bad Request."},
        413: {"description": "Payload Too Large."},
    },
)
def get_stations(
    station_ids: Optional[List[str]] = Query(
        None,
        description="List of station IDs to filter",
        examples=["POTS00DEU", "P04100USA"],
    ),
    networks: Optional[List[str]] = Query(
        None,
        description="List of networks to filter",
        examples=["IGS", "EPN"],
    ),
    skip: int = Query(0, ge=0, description="Number of stations to skip"),
    limit: int = Query(
        100, ge=1, le=500, description="Maximum number of stations to return"
    ),
):
    """Query all stations."""


@router.get(
    "/{station_id}",
    summary="Get details for a specific station",
    response_model=Station,
    responses={
        200: {
            "content": {
                "application/json": {},
                "application/json+ld": {},
                "application/ascii": {},
            },
            "description": "Successful retrieval of station details.",
        },
        400: {"description": "Bad Request."},
        404: {"description": "Station ID not found in the catalog."},
        413: {"description": "Payload Too Large."},
    },
)
def get_station(
    station_id: str = Path(
        ..., description="9-character IGS station identifier", examples="POTS00DEU"
    ),
):
    """Get a single station by ID."""

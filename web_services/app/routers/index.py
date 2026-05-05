import typing

from fastapi import APIRouter
from pydantic import BaseModel


class ConformanceSchema(BaseModel):
    title: str
    conforms_to: typing.List[str]
    limits: typing.Optional[typing.Dict[str, typing.Dict[str, int]]]


router = APIRouter()


@router.get("/conformance")
def get_conformance() -> ConformanceSchema:
    return ConformanceSchema(
        title="IGS Web Services",
        conforms_to=["https://igs.org/spec/api/raw-observations/v1"],
        limits={
            "https://igs.org/spec/api/raw-observations/v1": {
                "max_epochs": 115200,
                "max_stations": 1,
            }
        },
    )

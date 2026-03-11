from fastapi import FastAPI, Depends
from app.dependencies.auth import authenticate
from app.routers import stations, availability, observations

app = FastAPI(
    title="GNSS Web Service API",
    description="Canonical Web Service API for IGS-compliant data providers. Optimized for columnar streaming via Apache Arrow IPC.",
    version="0.1.0",
)

app.include_router(stations.router, dependencies=[Depends(authenticate)])
app.include_router(availability.router, dependencies=[Depends(authenticate)])
app.include_router(observations.router, dependencies=[Depends(authenticate)])

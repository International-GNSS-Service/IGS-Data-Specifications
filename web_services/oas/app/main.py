from fastapi import FastAPI
from app.routers import stations, availability, observations

app = FastAPI(
    title="GNSS Web Service API",
    description="Canonical Web Service API for IGS-compliant data providers. Optimized for columnar streaming via Apache Arrow IPC.",
    version="0.1.0",
)

app.include_router(stations.router)
app.include_router(availability.router)
app.include_router(observations.router)

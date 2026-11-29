from fastapi import FastAPI

app = FastAPI(
    title="Community Local Pulse",
    description="Multilingual voice-first public transport assistant",
    version="0.1.0"
)


@app.get("/")
def home():
    return {
        "project": "Community Local Pulse",
        "message": "Backend is running successfully"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "backend": "online"
    }

from route_api import router as route_router

app.include_router(route_router)

from auth_api import router as auth_router

app.include_router(auth_router)

from journey_api import router as journey_router

app.include_router(journey_router)

from gps_api import router as gps_router

app.include_router(gps_router)

from passenger_api import router as passenger_router

app.include_router(passenger_router)